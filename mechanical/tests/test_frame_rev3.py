"""Frame rev3: the anchor pair and the studs below the shelf (MECH-ANCHOR, MECH-LOCK). Each gate has a good case and
bad cases. The bad cases change one value of a component or of the design file, not the gate code."""

import dataclasses

import numpy as np
import pytest
import trimesh
from build123d import Box, Pos, Rot

from rccar_mech import checks, frame_gates, meshdist, models
from rccar_mech.models import frame_rev3 as model
from rccar_mech.parts import anchor as anchor_part


@pytest.fixture(scope="module")
def built():
    cfg = models.config("frame_rev3")
    facts, comp = model.resolve(cfg)
    asm = model.assemble(comp["chassis"], comp["lock.deck"], cfg, facts["print.toml"])
    return asm, cfg, facts, comp


def stud_d(built):
    _, _, facts, comp = built
    return model.stud_hole_d(comp["lock.deck"], facts["print.toml"])


def anchor_errors(built, asm=None, cfg=None):
    a, c, _, comp = built
    return frame_gates.anchor_findings(asm or a, comp["chassis"], cfg or c, stud_d(built))


def with_front(built, part):
    _, cfg, facts, comp = built
    return model.assemble(comp["chassis"], comp["lock.deck"], cfg, facts["print.toml"], {"anchor_front": part})


# ---- mesh tools -----------------------------------------------------------------------------------------------


def test_point_to_mesh_distance_on_a_known_box():
    box = trimesh.creation.box((10, 10, 10))
    pts = np.array([[0, 0, 0], [5, 0, 0], [8, 0, 0], [8, 8, 8], [0, 0, 5.5]])
    d = [meshdist.max_distance(p[None, :], box) for p in pts]
    assert d == pytest.approx([5.0, 0.0, 3.0, 3 * 3**0.5, 0.5])


# ---- MECH-ANCHOR -------------------------------------------------------------------------------------------------


def test_anchor_pair_passes(built):
    assert anchor_errors(built) == []


def test_chassis_holes_of_the_model(built):
    asm, _, _, comp = built
    ch = comp["chassis"]
    for label in ("anchor_front", "anchor_rear"):
        part = frame_gates.by_label(asm)[label]
        holes = [h for h in checks.holes(part) if abs(h.diameter - 5.0) < 1e-6]
        assert len(holes) == 2
        assert abs(holes[0].y - holes[1].y) == pytest.approx(66.0)
        assert {round(h.z, 6) for h in holes} == {round(ch.shelf_top_z - 9.0, 6)}


def test_anchor_pair_is_268_end_to_end_and_centered(built):
    asm = built[0]
    parts = frame_gates.by_label(asm)
    f, r = parts["anchor_front"].bounding_box(), parts["anchor_rear"].bounding_box()
    assert f.max.X - r.min.X == pytest.approx(268.0)
    assert f.max.X + r.min.X == pytest.approx(0.0)
    assert f.max.Y - f.min.Y == pytest.approx(80.0)


def test_267_mm_span_fails(built):
    _, cfg, facts, comp = built
    short = dataclasses.replace(comp["chassis"], span=267.0)
    asm = model.assemble(short, comp["lock.deck"], cfg, facts["print.toml"])
    assert any("surface distance" in f.message for f in anchor_errors(built, asm))


def test_anchor_that_is_not_turned_fails(built):
    _, cfg, _, comp = built
    ch = comp["chassis"]
    part = anchor_part.base(ch.anchor)
    for c in anchor_part.stud_cutters(ch.anchor, anchor_part.studs_stl(cfg, ch, 1), stud_d(built)):
        part -= c
    wrong = Pos(ch.center_x + ch.span / 2, 0, ch.shelf_top_z) * Rot(0, 0, 90) * part
    errs = anchor_errors(built, with_front(built, wrong))
    assert any(f.where == "anchor_front" and "box" in f.message for f in errs)


def test_moved_chassis_hole_fails(built):
    _, cfg, _, comp = built
    ch = comp["chassis"]
    moved = dataclasses.replace(ch, anchor=dataclasses.replace(ch.anchor, hole_x=34.0))
    part = anchor_part.anchor(moved, cfg, stud_d(built), 1)
    assert any("68.000 mm apart" in f.message for f in anchor_errors(built, with_front(built, part)))


def test_wider_shelf_fails(built):
    _, cfg, _, comp = built
    ch = comp["chassis"]
    wide = dataclasses.replace(ch, anchor=dataclasses.replace(ch.anchor, shelf_x=82.0))
    part = anchor_part.anchor(wide, cfg, stud_d(built), 1)
    errs = anchor_errors(built, with_front(built, part))
    assert any("box" in f.message for f in errs) and any("volume" in f.message for f in errs)


def test_extra_hole_in_the_shelf_fails(built):
    _, cfg, _, comp = built
    ch = comp["chassis"]
    part = anchor_part.anchor(ch, cfg, stud_d(built), 1)
    part -= Pos(120, 0, ch.shelf_top_z - 2) * Box(3, 3, 4)
    assert any("volume" in f.message for f in anchor_errors(built, with_front(built, part)))


def test_pair_check_finds_a_wrong_span(built):
    """The pair check on its own: anchors placed for 267 mm, facts say 268 mm."""
    _, cfg, facts, comp = built
    short = dataclasses.replace(comp["chassis"], span=267.0)
    parts = frame_gates.by_label(model.assemble(short, comp["lock.deck"], cfg, facts["print.toml"]))
    msgs = [f.message for f in frame_gates._pair(parts, comp["chassis"])]
    assert any("span 267.000" in m for m in msgs)


# ---- MECH-LOCK below the shelf -----------------------------------------------------------------------------------


def lock_errors(built, **change):
    _, cfg, facts, comp = built
    cfg = {**cfg, **change}
    asm = model.assemble(comp["chassis"], comp["lock.deck"], cfg, facts["print.toml"])
    return frame_gates.lock_below_shelf(asm, comp["chassis"], comp["lock.deck"], cfg)


def test_studs_have_room_below_the_shelf(built):
    assert lock_errors(built) == []


def test_stud_10_mm_from_the_edge_fails(built):
    errs = lock_errors(built, stud_x=124.0)
    assert any("free zone" in f.message for f in errs)


def test_head_without_wrench_room_fails(built):
    errs = lock_errors(built, stud_x=118.0)
    assert errs and all("wrench" in f.message for f in errs)


def test_studs_do_not_touch_the_chassis_zone(built):
    asm = built[0]
    parts = checks.parts(asm)
    assert checks.interference(parts) == []
    labels = {p.label for p in parts}
    assert {"ref_stud_fl", "ref_stud_fr", "ref_stud_rl", "ref_stud_rr"} <= labels
    assert {"ref_chassis_zone_front", "ref_chassis_zone_rear"} <= labels
