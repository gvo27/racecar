"""Frame rev3: vehicle fit (MECH-FOOT), deck removal (MECH-PATH) and assumed ranges (MECH-RANGE)."""

import copy
import dataclasses

import pytest
from build123d import Box, Pos

from rccar_mech import frame_gates, gates
from rccar_mech.models import frame_rev3 as model


@pytest.fixture(scope="module")
def built(frame_rev3_full):
    return frame_rev3_full


def foot(built, asm=None, chassis=None):
    a, cfg, _, comp = built
    return frame_gates.footprint(asm or a, chassis or comp["chassis"], cfg)


def ctx(built, cfg=None, facts=None):
    asm, c, f, comp = built
    return gates.Context("frame_rev3", asm, cfg or c, facts or f, comp, None)


def test_footprint_passes(built):
    assert foot(built) == []


def test_deck_lifts_off_with_the_payload(built):
    asm, cfg, _, _ = built
    assert [f for dx in (0.0, -cfg["span_tol"], cfg["span_tol"]) for f in frame_gates.removal_path(asm, cfg, dx)] == []


def test_owner_statements_are_facts_with_a_date(built):
    hw = built[2]["hardware.toml"]
    for table in ("anchor_owner", "anchor_span"):
        assert hw[table]["status"] == "confirmed" and "2026-12-01" in hw[table]["source"]


# ---- MECH-FOOT bad cases ----------------------------------------------------------------------------------------


def test_part_outside_the_footprint_fails(built):
    _, cfg, facts, comp = built
    asm = model.assemble_all(comp, cfg, facts, extra={"ref_pcb_extra": Pos(0, 95, 80) * Box(10, 6, 5)})
    assert any("outside the footprint" in f.message for f in foot(built, asm))


def test_part_over_a_tyre_fails(built):
    _, cfg, facts, comp = built
    asm = model.assemble_all(comp, cfg, facts, extra={"ref_pi_extra": Pos(128, 75, 120) * Box(10, 10, 5)})
    assert any("tyre_fl envelope" in f.message for f in foot(built, asm))


def test_deck_wider_than_80_mm_over_an_anchor_fails(built):
    _, cfg, facts, comp = built
    wide = {**cfg, "end_half_width": 42.0}
    asm = model.assemble_all(comp, wide, facts)
    assert any("wide above the" in f.message for f in foot(built, asm))


def test_narrower_car_fails(built):
    ch = dataclasses.replace(built[3]["chassis"], track=150.0)
    assert any("outside the footprint" in f.message for f in foot(built, chassis=ch))


# ---- MECH-PATH bad case -----------------------------------------------------------------------------------------


def test_part_in_the_lift_path_fails(built):
    _, cfg, facts, comp = built
    z = comp["chassis"].shelf_top_z + cfg["deck_t"]
    asm = model.assemble_all(comp, cfg, facts, extra={"ref_chassis_bar": Pos(-60, 0, z + 40) * Box(20, 20, 4)})
    assert any("ref_chassis_bar" in f.message for f in frame_gates.removal_path(asm, cfg))


# ---- MECH-RANGE -------------------------------------------------------------------------------------------------


def test_each_fit_value_is_confirmed_or_has_a_range(built):
    _, cfg, facts, _ = built
    cases, missing = frame_gates.range_cases(facts, cfg)
    assert missing == []
    assert len(cases) == 2 * sum(1 for i in cfg["range_checks"] if facts[i["file"]][i["table"]]["status"] == "assumed")


def test_missing_range_is_not_checked(built):
    _, cfg, facts, _ = built
    f2 = copy.deepcopy(facts)
    del f2["hardware.toml"]["pi5_heights"]["top_range"]
    _, missing = frame_gates.range_cases(f2, cfg)
    assert missing == ["hardware.toml [pi5_heights] top"]


def test_value_that_fits_at_nominal_but_not_at_one_end_fails(built):
    """A board that is 2 mm too tall at the top of its range reaches the lidar band."""
    _, cfg, facts, _ = built
    f2 = copy.deepcopy(facts)
    f2["hardware.toml"]["pcb_rev3_heights"]["top_range"] = [18.0, 36.0]
    cases, _ = frame_gates.range_cases(f2, cfg)
    one = [c for c in cases if c[1] == "pcb_rev3_heights"]
    msgs = [f.message for f in frame_gates.range_findings(ctx(built, facts=f2), one)]
    assert len(msgs) == 1 and "MECH-FOV fail" in msgs[0] and "optical band" in msgs[0]


def test_value_outside_its_range_is_an_error(built):
    _, cfg, facts, _ = built
    f2 = copy.deepcopy(facts)
    f2["hardware.toml"]["pi5_heights"]["top_range"] = [18.0, 20.0]
    with pytest.raises(ValueError, match="outside its range"):
        frame_gates.range_cases(f2, cfg)


def test_partial_payload_profile_is_an_error(built):
    cfg = copy.deepcopy(built[1])
    del cfg["profile"]["components"]["connector.usb_eth"]
    with pytest.raises(gates.GateError, match="connector.usb_eth"):
        model.build(cfg)
