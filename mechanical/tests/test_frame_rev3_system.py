"""Full-system view (owner 2026-12-05): the frame and the payload on a staged chassis (the rev2 chassis envelopes:
wheels, battery and holder, motor barrel). It is for human viewing only: the gate assembly stays without the
staged chassis. Rev3 does not use the body posts (plan README of rev3), so the view has none."""

import pytest

from rccar_mech import models, params, refs
from rccar_mech.models import frame_rev3 as model

STAGED = {
    "ref_wheel_fl",
    "ref_wheel_fr",
    "ref_wheel_rl",
    "ref_wheel_rr",
    "ref_battery",
    "ref_battery_holder",
    "ref_motor_barrel",
}


@pytest.fixture(scope="module")
def system(frame_rev3_full):
    asm, cfg, _, _ = frame_rev3_full
    return asm, model.system_view(asm, cfg)


def test_system_view_has_the_assembly_and_the_staged_chassis(system):
    asm, view = system
    labels = [p.label for p in view.children]
    assert len(labels) == len(set(labels))
    assert {p.label for p in asm.children} | STAGED == set(labels)


def test_gate_assembly_has_no_staged_chassis(system):
    asm, _ = system
    assert not STAGED & {p.label for p in asm.children}


def test_wheels_stand_on_the_ground_at_the_wheelbase():
    hw = params.load_facts(params.config_path("hardware.toml"))
    wheels = {w.label: w.bounding_box() for w in refs.wheels(hw, steer_margin=False)}
    wb, w = hw["tt02"]["wheelbase"], hw["wheels"]
    for label, b in wheels.items():
        assert b.min.Z == pytest.approx(0.0, abs=1e-6), label
        assert abs(b.center().X) == pytest.approx(wb / 2), label
        assert b.size.Z == pytest.approx(w["tyre_d"]), label
        assert b.size.Y == pytest.approx(w["tyre_w"]), label


def test_system_view_shows_the_tyres_without_the_steer_margin(system):
    hw = params.load_facts(params.config_path("hardware.toml"))
    _, view = system
    fl = next(p for p in view.children if p.label == "ref_wheel_fl").bounding_box()
    assert fl.size.Z == pytest.approx(hw["wheels"]["tyre_d"])


def test_parts_of_the_view_are_copies(system):
    """The view must not reparent the parts of the cached assembly (lesson 1)."""
    asm, _ = system
    assert all(p.parent is asm for p in asm.children)


def test_model_without_a_system_view_has_none():
    assert not hasattr(models.module("test_bracket"), "system_view")


def test_system_view_has_no_body_posts(system):
    _, view = system
    assert not [p.label for p in view.children if p.label.startswith("ref_body_post_")]
