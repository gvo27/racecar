"""The lock coupon, and the swap of the fastener size: the same gates run on the lock joint with M4 and with M5, and
only [profile.components] changes."""

import copy

import pytest

from rccar_mech import cli, components, frame_gates, gates, models

GATES = ["MECH-ANCHOR", "MECH-LOCK", "MECH-MATE", "MECH-CONT", "MECH-PATH", "MECH-INTERFERE", "MECH-WALL", "MECH-BED"]


def states(cfg, model="lock_coupon"):
    asm = models.module(model).build(cfg)
    facts = cli._facts()
    prof = gates.load_profile(cfg, components.COMPONENTS)
    ctx = gates.Context(model, asm, cfg, facts, components.COMPONENTS.resolve(prof.components, facts), None)
    return {r.id: r for r in (gates.run_one(g, ctx, frame_gates.REGISTRY) for g in GATES)}


def with_lock(name, model="lock_coupon"):
    """The design file of the model, with only the lock component changed."""
    cfg = copy.deepcopy(models.config(model))
    cfg["profile"]["components"]["lock.deck"] = name
    return cfg


def test_m4_coupon_passes():
    got = states(with_lock("m4_stud_wing"))
    assert {k: r.state for k, r in got.items()} == dict.fromkeys(GATES, "pass")


def test_m5_in_the_m4_deck_fails_the_lock_gate():
    """An M5 stud nut and washer need a deeper pocket: the 6.5 mm deck leaves a thin wall."""
    got = states(with_lock("m5_stud_wing"))
    assert got["MECH-LOCK"].state == "fail"
    assert any("wall above the pocket" in f.message for f in got["MECH-LOCK"].findings)


@pytest.mark.parametrize("lock", ["m4_stud_wing", "m5_stud_wing"])
def test_lock_joint_passes_with_m4_and_m5(lock):
    """The same design file and gate code. Only the lock component changes."""
    got = states(with_lock(lock, "lock_joint"), "lock_joint")
    assert {k: r.state for k, r in got.items()} == dict.fromkeys(GATES, "pass")


@pytest.mark.parametrize("model", ["lock_coupon", "lock_joint"])
def test_cli_check_of_the_coupon(tmp_path, model):
    assert cli.main(["build", model, "--out", str(tmp_path), "--no-previews"]) == 0
    assert cli.main(["check", model, "--out", str(tmp_path)]) == 0
