"""Gate registry, component roles and profiles (rccar_mech.gates)."""

import json
from dataclasses import dataclass

import pytest

from rccar_mech import checks, cli, gates

# ---- toy components and gates: they use only the public API ------------------------------------------------------


@dataclass(frozen=True)
class Bolt:
    name: str
    thread_d: float
    clear_d: float | None


@dataclass(frozen=True)
class Chassis:
    name: str
    mount_span: float


@dataclass(frozen=True)
class Sensor:
    name: str
    height: float


def toy_registry():
    """A registry with one gate that needs a fastener and one that needs a sensor."""
    reg = gates.Registry()
    comps = gates.Components()
    comps.contract("fastener", ("thread_d", "clear_d"))
    comps.contract("sensor", ("height",))
    comps.add("fastener", "m3", lambda facts: Bolt("m3", 3.0, 3.4))
    comps.add("fastener", "m4", lambda facts: Bolt("m4", 4.0, 4.5))
    comps.add("fastener", "m4_unmeasured", lambda facts: Bolt("m4_unmeasured", 4.0, None))
    comps.add("fastener", "m4_wrong", lambda facts: Bolt("m4_wrong", 4.0, 3.9))
    comps.contract("chassis", ("mount_span",))
    comps.add("chassis", "tt02", lambda facts: Chassis("tt02", 268.0))
    comps.add("chassis", "other", lambda facts: Chassis("other", 250.0))
    comps.add("sensor", "small", lambda facts: Sensor("small", 30.0))
    comps.add("sensor", "tall", lambda facts: Sensor("tall", 80.0))

    @reg.gate("TOY-CLEAR", roles=("fastener.lock",), summary="clearance hole larger than the thread")
    def clear(ctx):
        b = ctx.component("fastener.lock")
        d = gates.need(b.clear_d, f"{b.name} clearance hole")
        if d <= b.thread_d:
            return [checks.Finding("TOY-CLEAR", "error", b.name, f"hole {d} <= thread {b.thread_d}")]
        return []

    @reg.gate("TOY-HEIGHT", roles=("sensor.top",), summary="sensor below the height limit")
    def height(ctx):
        s = ctx.component("sensor.top")
        limit = ctx.cfg["height_max"]
        if s.height > limit:
            return [checks.Finding("TOY-HEIGHT", "error", s.name, f"{s.height} > {limit}")]
        return []

    @reg.gate("TOY-SPAN", roles=("chassis",), summary="the deck spans the chassis mounts")
    def span(ctx):
        c = ctx.component("chassis")
        if c.mount_span > ctx.cfg["deck_max"]:
            return [checks.Finding("TOY-SPAN", "error", c.name, f"{c.mount_span} > {ctx.cfg['deck_max']}")]
        return []

    @reg.gate("TOY-NA", summary="does not apply")
    def na(ctx):
        raise gates.NotApplicable("no part of this kind")

    @reg.gate("TOY-CRASH", summary="crashes")
    def crash(ctx):
        raise ValueError("bad shape")

    return reg, comps


def profile(gate_ids, comps):
    return {"profile": {"gates": list(gate_ids), "components": dict(comps)}, "height_max": 50.0, "deck_max": 260.0}


def run(cfg, reg_comps=None):
    reg, comps = reg_comps or toy_registry()
    prof = gates.load_profile(cfg, comps)
    ctx = gates.Context("toy", None, cfg, {}, comps.resolve(prof.components, {}), None)
    return {r.id: r for r in gates.run(prof, ctx, reg)}


def states(results):
    return {k: r.state for k, r in results.items()}


# ---- states ---------------------------------------------------------------------------------------------------


def test_good_profile_passes():
    r = run(profile(["TOY-CLEAR", "TOY-HEIGHT"], {"fastener.lock": "m4", "sensor.top": "small"}))
    assert states(r) == {"TOY-CLEAR": "pass", "TOY-HEIGHT": "pass"}


def test_wrong_component_fails_its_gate():
    r = run(profile(["TOY-CLEAR"], {"fastener.lock": "m4_wrong"}))
    assert r["TOY-CLEAR"].state == "fail"
    assert [f.id for f in r["TOY-CLEAR"].findings] == ["TOY-CLEAR"]


def test_missing_measurement_is_not_checked_never_pass():
    r = run(profile(["TOY-CLEAR"], {"fastener.lock": "m4_unmeasured"}))
    assert r["TOY-CLEAR"].state == "not_checked"
    assert "clearance hole" in r["TOY-CLEAR"].reason


def test_not_applicable_and_crash():
    r = run(profile(["TOY-NA", "TOY-CRASH"], {}))
    assert r["TOY-NA"].state == "not_applicable"
    assert r["TOY-CRASH"].state == "error"
    assert "ValueError" in r["TOY-CRASH"].reason


# ---- configuration errors -------------------------------------------------------------------------------------


def test_unknown_gate_is_an_error():
    r = run(profile(["TOY-NOPE"], {}))
    assert r["TOY-NOPE"].state == "error"


def test_missing_role_is_an_error():
    r = run(profile(["TOY-CLEAR"], {}))
    assert r["TOY-CLEAR"].state == "error"
    assert "fastener.lock" in r["TOY-CLEAR"].reason


def test_empty_selection_is_an_error():
    _, comps = toy_registry()
    with pytest.raises(gates.GateError, match="no gate"):
        gates.load_profile(profile([], {}), comps)


def test_duplicate_gate_in_profile_is_an_error():
    _, comps = toy_registry()
    with pytest.raises(gates.GateError, match="twice"):
        gates.load_profile(profile(["TOY-NA", "TOY-NA"], {}), comps)


def test_duplicate_gate_id_is_an_error():
    reg, _ = toy_registry()
    with pytest.raises(gates.GateError, match="TOY-NA"):
        reg.add(gates.Gate("TOY-NA", (), lambda ctx: [], ""))


def test_role_of_an_unknown_kind_is_an_error():
    _, comps = toy_registry()
    with pytest.raises(gates.GateError, match="unknown kind"):
        gates.load_profile(profile(["TOY-NA"], {"motor.drive": "m4"}), comps)


def test_unknown_component_is_an_error():
    _, comps = toy_registry()
    with pytest.raises(gates.GateError, match="unknown component"):
        comps.resolve({"fastener.lock": "m5"}, {})


def test_component_of_the_wrong_kind_breaks_the_contract():
    """A sensor in a fastener role: the role kind (text before the dot) selects the contract."""
    _, comps = toy_registry()
    with pytest.raises(gates.GateError, match="unknown component"):
        comps.resolve({"fastener.lock": "small"}, {})
    comps.add("fastener", "not_a_bolt", lambda facts: Sensor("not_a_bolt", 10.0))
    with pytest.raises(gates.GateError, match="contract"):
        comps.resolve({"fastener.lock": "not_a_bolt"}, {})


# ---- swap one component at a time: only the profile changes ----------------------------------------------------


BASE = {"fastener.lock": "m4", "sensor.top": "small", "chassis": "other"}
SWAP = ["TOY-CLEAR", "TOY-HEIGHT", "TOY-SPAN"]


@pytest.mark.parametrize(
    ("change", "expect"),
    [
        ({}, {}),
        ({"fastener.lock": "m3"}, {}),
        ({"fastener.lock": "m4_wrong"}, {"TOY-CLEAR": "fail"}),
        ({"sensor.top": "tall"}, {"TOY-HEIGHT": "fail"}),
        ({"chassis": "tt02"}, {"TOY-SPAN": "fail"}),
    ],
)
def test_swap_one_component_in_the_profile(change, expect):
    """Fastener, sensor, chassis: one change at a time, only in the profile. Only the gate of that role changes."""
    got = states(run(profile(SWAP, {**BASE, **change})))
    assert got == {g: expect.get(g, "pass") for g in SWAP}


# ---- the base gates and the CLI -------------------------------------------------------------------------------


def test_base_gates_are_registered():
    for gid in gates.BASE_GATES:
        assert gates.REGISTRY.get(gid).id == gid


def test_default_profile_is_the_base_gates():
    prof = gates.load_profile({}, gates.COMPONENTS)
    assert prof.gates == gates.BASE_GATES
    assert prof.components == {}


def test_cli_reports_each_gate(tmp_path):
    assert cli.main(["build", "test_bracket", "--out", str(tmp_path)]) == 0
    assert cli.main(["check", "test_bracket", "--out", str(tmp_path)]) == 0
    rep = json.loads((tmp_path / "report.json").read_text())
    got = {g["id"]: g["state"] for g in rep["gates"]}
    assert got == dict.fromkeys(gates.BASE_GATES, "pass")
    assert rep["not_checked"] == []


def test_release_refuses_not_checked(tmp_path, monkeypatch):
    """A not_checked gate: check exits 0, check --release exits 1."""

    @gates.REGISTRY.gate("TEST-UNMEASURED", summary="test only")
    def unmeasured(ctx):
        gates.need(None, "a value that nobody measured")

    try:
        monkeypatch.setattr(gates, "BASE_GATES", (*gates.BASE_GATES, "TEST-UNMEASURED"))
        assert cli.main(["build", "test_bracket", "--out", str(tmp_path)]) == 0
        assert cli.main(["check", "test_bracket", "--out", str(tmp_path)]) == 0
        rep = json.loads((tmp_path / "report.json").read_text())
        assert rep["not_checked"] == ["TEST-UNMEASURED"]
        assert cli.main(["check", "test_bracket", "--release", "--out", str(tmp_path)]) == 1
    finally:
        gates.REGISTRY.remove("TEST-UNMEASURED")


def test_gate_error_exits_2(tmp_path, monkeypatch):
    monkeypatch.setattr(gates, "BASE_GATES", (*gates.BASE_GATES, "NO-SUCH-GATE"))
    assert cli.main(["build", "test_bracket", "--out", str(tmp_path)]) == 0
    assert cli.main(["check", "test_bracket", "--out", str(tmp_path)]) == 2
