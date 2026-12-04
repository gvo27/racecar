"""Frame rev3: the anchor pair and the studs below the shelf (MECH-ANCHOR, MECH-LOCK). Each gate has a good case and
bad cases. The bad cases change one value of a component or of the design file, not the gate code."""

import dataclasses

import numpy as np
import pytest
import trimesh
from build123d import Box, Pos, Rot

from rccar_mech import checks, components, frame_gates, meshdist, models, params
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
    asm = built[0]
    for label in ("anchor_front", "anchor_rear"):
        part = frame_gates.by_label(asm)[label]
        holes = [h for h in checks.holes(part) if abs(h.diameter - 5.0) < 1e-6]
        assert len(holes) == 2
        assert abs(holes[0].y - holes[1].y) == pytest.approx(66.0)
        # the chassis holes stay where the chassis has them: the owner shelf top minus 9.0 (the extension raises
        # only the shelf)
        owner_top = built[2]["hardware.toml"]["anchor_height"]["shelf_top_z"]
        assert {round(h.z, 6) for h in holes} == {round(owner_top - 9.0, 6)}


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


# ---- extended anchor and washers ---------------------------------------------------------------------------------


def test_extension_is_the_minimum_for_the_washer_margin(built):
    """Chassis bolt washer DIN 433 M4 (OD 8, owner 2026-12-03) at 5.0 mm below the shelf underside, margin 2.0: the
    shelf rises 4.0 + 2.0 - 5.0 = 1.0 mm. The leg bottom already has 16 - 9 - 4.0 = 3.0 mm, so the legs are not longer."""
    ch = built[3]["chassis"]
    assert ch.name == "tt02_extended_anchors"
    assert (ch.shelf_raise, ch.leg_extra) == pytest.approx((1.0, 0.0))
    assert ch.anchor.hole_z == pytest.approx(ch.owner_anchor.hole_z - 1.0)


def test_washers_fit_the_extended_anchors(built):
    asm, cfg, _, comp = built
    assert frame_gates.washer_fits(asm, comp["chassis"], comp["lock.deck"], cfg) == []


def test_owner_anchor_has_no_room_for_the_chassis_washer(built):
    """The unmodified anchor stays available (profile chassis = tt02_owner_anchors), but its chassis bolt washers
    come within 1.0 mm of the shelf underside (margin 2.0)."""
    _, cfg, facts, comp = built
    owner = components.tt02_owner_anchors(facts)
    asm = model.assemble(owner, comp["lock.deck"], cfg, facts["print.toml"])
    errs = frame_gates.washer_fits(asm, owner, comp["lock.deck"], cfg)
    assert len(errs) == 4 and all("not on the leg face" in f.message for f in errs)
    assert frame_gates.anchor_findings(asm, owner, cfg, stud_d(built)) == []


def test_material_in_the_extension_band_fails(built):
    _, cfg, _, comp = built
    ch = comp["chassis"]
    part = anchor_part.anchor(ch, cfg, stud_d(built), 1)
    gusset = Pos(ch.center_x + ch.span / 2 - 10, 0, ch.shelf_top_z - ch.anchor.shelf_t - ch.shelf_raise / 2) * Box(
        4, 10, ch.shelf_raise
    )
    errs = anchor_errors(built, with_front(built, part + gusset))
    assert any("shelf raise band" in f.message for f in errs)


def test_head_washer_over_the_shelf_edge_fails(built):
    _, cfg, facts, comp = built
    near = {**cfg, "stud_x": 108.0}
    asm = model.assemble(comp["chassis"], comp["lock.deck"], near, facts["print.toml"])
    errs = frame_gates.washer_fits(asm, comp["chassis"], comp["lock.deck"], near)
    assert any("not on the shelf underside" in f.message for f in errs)


def test_reference_step_is_the_checked_owner_anchor(built):
    """mechanical/reference/tt02_anchor_owner.step (for SolidWorks) is the parametric owner anchor that MECH-ANCHOR
    compares with the owner STL: same volume and box."""
    from build123d import import_step

    step = import_step(params.repo_path("mechanical/reference/tt02_anchor_owner.step"))
    base = anchor_part.base(built[3]["chassis"].owner_anchor)
    assert sum(s.volume for s in step.solids()) == pytest.approx(base.volume, abs=1e-3)
    bs, bb = step.bounding_box(), base.bounding_box()
    assert (bs.min - bb.min).length < 1e-3 and (bs.max - bb.max).length < 1e-3
    owner = trimesh.load(str(params.repo_path("mechanical/reference/tt02_anchor_owner.stl")))
    assert base.volume == pytest.approx(owner.volume, abs=0.1)


def test_foot_under_a_leg_of_the_extended_anchor_fails(built):
    """Material below the extended legs: the band removal must not drop it."""
    _, cfg, _, comp = built
    ch = comp["chassis"]
    part = anchor_part.anchor(ch, cfg, stud_d(built), 1)
    z_leg_bottom = ch.shelf_top_z - ch.anchor.depth
    x_face = ch.center_x + ch.span / 2
    foot = Pos(x_face - 2, 33.0, z_leg_bottom - 1) * Box(4, 14, 2)
    errs = anchor_errors(built, with_front(built, part + foot))
    assert any("below the extended legs" in f.message for f in errs)


def test_band_of_the_wrong_shape_fails(built):
    """The shelf raise band must be the two leg boxes: extra material in the band, outside the legs, fails."""
    _, cfg, _, comp = built
    ch = comp["chassis"]
    part = anchor_part.anchor(ch, cfg, stud_d(built), 1)
    z_band = ch.shelf_top_z - ch.anchor.shelf_t - ch.shelf_raise / 2
    x_face = ch.center_x + ch.span / 2
    moved = Pos(x_face - 2, 0, z_band) * Box(4, 4, ch.shelf_raise)  # a block between the legs, in the band
    errs = anchor_errors(built, with_front(built, part + moved))
    assert any("shelf raise band" in f.message for f in errs)
