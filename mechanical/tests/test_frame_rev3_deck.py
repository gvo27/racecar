"""Frame rev3: the deck on four M4 studs (MECH-MATE, MECH-LOCK on the deck, MECH-CONT, MECH-PATH, MECH-BED). Each
gate has a good case and bad cases. A bad case changes one value or one part, not the gate code."""

import dataclasses

import pytest
from build123d import Box, Pos

from rccar_mech import checks, frame_gates, models
from rccar_mech.models import frame_rev3 as model
from rccar_mech.parts import deck as deck_part


@pytest.fixture(scope="module")
def built():
    cfg = models.config("frame_rev3")
    facts, comp = model.resolve(cfg)
    asm = model.assemble(comp["chassis"], comp["lock.deck"], cfg, facts["print.toml"])
    return asm, cfg, facts, comp


def variant(built, cfg_change=None, lock=None, replace=None, extra=None):
    _, cfg, facts, comp = built
    cfg = {**cfg, **(cfg_change or {})}
    lk = lock or comp["lock.deck"]
    asm = model.assemble(comp["chassis"], lk, cfg, facts["print.toml"], replace, extra)
    return asm, cfg, lk


def gate(name, built, asm, cfg, lk=None):
    _, _, facts, comp = built
    ch, lk, pr = comp["chassis"], lk or comp["lock.deck"], facts["print.toml"]
    if name == "MATE":
        return frame_gates.mate(asm, ch, lk, cfg, pr)
    if name == "LOCK":
        return frame_gates.lock_below_shelf(asm, ch, lk, cfg) + frame_gates.lock_on_deck(asm, ch, lk, cfg, pr)
    if name == "CONT":
        return frame_gates.continuity(asm, cfg)
    if name == "PATH":
        return [f for dx in (0.0, -cfg["span_tol"], cfg["span_tol"]) for f in frame_gates.removal_path(asm, cfg, dx)]
    raise KeyError(name)


def deck_with(built, cut=None, add=None, z=0.0):
    _, cfg, facts, comp = built
    d = model.deck(comp["chassis"], comp["lock.deck"], cfg, facts["print.toml"])
    if cut is not None:
        d -= cut
    if add is not None:
        d += add
    return Pos(0, 0, z) * d if z else d


@pytest.mark.parametrize("name", ["MATE", "LOCK", "CONT", "PATH"])
def test_good_deck_passes(built, name):
    asm, cfg, _, _ = built
    assert gate(name, built, asm, cfg) == []


def test_no_part_overlaps(built):
    assert checks.interference(checks.parts(built[0])) == []


def test_deck_fits_the_bed_and_the_width_limits(built):
    asm, _, facts, _ = built
    d = frame_gates.by_label(asm)["deck"]
    assert checks.bed_fit(d, facts["print.toml"]) == []
    bb = d.bounding_box()
    assert bb.max.X - bb.min.X <= 268.0
    ch = built[3]["chassis"]
    inner = ch.span / 2 - ch.anchor.shelf_y  # shelf inner edge
    for sx in (1, -1):  # the whole zone over each anchor: 80 mm or less
        zone = Pos(sx * (inner + 100) / 2 + sx * inner / 2, 0, bb.center().Z) * Box(100, 400, 50)
        sb = frame_gates.as_shape(d.intersect(zone)).bounding_box()
        assert sb.max.Y - sb.min.Y <= ch.anchor.shelf_x + 1e-6


# ---- bad cases --------------------------------------------------------------------------------------------------


def test_deck_hole_moved_1_mm_fails(built):
    _, cfg, facts, comp = built
    lk, pr = comp["lock.deck"], facts["print.toml"]
    studs = [(x + (1.0 if (x > 0 and y > 0) else 0.0), y) for x, y in model.anchor_part.studs_car(cfg)]
    moved = deck_part.deck(cfg, lk, pr, studs, comp["chassis"].shelf_top_z)
    asm, cfg, _ = variant(built, replace={"deck": moved})
    assert any("deck hole" in f.message for f in gate("MATE", built, asm, cfg))


def test_threaded_deck_hole_fails(built):
    """A deck hole of the thread size (tapped) is not a clearance hole."""
    _, cfg, facts, comp = built
    lk = dataclasses.replace(
        comp["lock.deck"], clear_d=comp["lock.deck"].thread_d - facts["print.toml"]["limits"]["hole_comp"]
    )
    tapped = model.deck(comp["chassis"], lk, cfg, facts["print.toml"])
    asm, cfg, _ = variant(built, replace={"deck": tapped})
    msgs = [f.message for f in gate("MATE", built, asm, cfg)]
    assert any("no deck hole" in m for m in msgs) and any("slot narrower" in m for m in msgs)


def test_short_bolt_fails(built):
    lk = dataclasses.replace(built[3]["lock.deck"], lengths=(12.0, 16.0))
    asm, cfg, lk = variant(built, lock=lk)
    msgs = [f.message for f in gate("LOCK", built, asm, cfg, lk)]
    assert any("no store length" in m for m in msgs) and any("below the full wing nut" in m for m in msgs)


def test_pocket_that_touches_the_stud_nut_fails(built):
    asm, cfg, _ = variant(built, {"pocket_gap": -0.6})
    assert any("deck to stud gap" in f.message for f in gate("LOCK", built, asm, cfg))


def test_thin_wall_above_the_pocket_fails(built):
    asm, cfg, _ = variant(built, {"deck_t": 5.5})
    assert any("wall above the pocket" in f.message for f in gate("LOCK", built, asm, cfg))


def test_deeper_pocket_in_the_geometry_fails(built):
    """The design file is unchanged; only the deck geometry has a deeper pocket. MECH-LOCK measures the deck."""
    _, cfg, facts, comp = built
    deeper = model.deck(comp["chassis"], comp["lock.deck"], {**cfg, "pocket_gap_z": 1.9}, facts["print.toml"])
    asm, cfg, _ = variant(built, replace={"deck": deeper})
    assert any("wall above the pocket" in f.message for f in gate("LOCK", built, asm, cfg))


def test_washer_ring_over_the_slot_fails(built):
    asm, cfg, _ = variant(built, {"span_tol": 2.0})
    assert any("washer ring" in f.message and "stud r" in f.where for f in gate("LOCK", built, asm, cfg))


def test_blocked_wrench_fails(built):
    asm, cfg, _ = variant(built, {"stud_x": 118.0})
    assert any("wrench" in f.message for f in gate("LOCK", built, asm, cfg))


def test_blocked_wing_nut_fails(built):
    """A part 14 mm from a stud axis: outside the wing sweep (10 mm), inside the finger room (20 mm)."""
    _, cfg, _, comp = built
    z = comp["chassis"].shelf_top_z + cfg["deck_t"]
    block = Pos(cfg["stud_x"] - 14, cfg["stud_y"], z + 5) * Box(4, 4, 10)
    asm, cfg, _ = variant(built, extra={"ref_block": block})
    assert any("finger room" in f.message for f in gate("LOCK", built, asm, cfg))


def test_washer_over_an_edge_fails(built):
    asm, cfg, _ = variant(built, {"stud_y": 36.0})
    assert any("over an edge" in f.message for f in gate("LOCK", built, asm, cfg))


def test_deck_in_two_solids_fails(built):
    gap = Pos(0, 0, 60) * Box(1, 400, 100)
    asm, cfg, _ = variant(built, replace={"deck": deck_with(built, cut=gap)})
    assert any("2 solids" in f.message for f in gate("CONT", built, asm, cfg))


def test_deck_that_misses_one_shelf_fails(built):
    """The deck ends before the rear shelf (cut at x < -100)."""
    short = deck_with(built, cut=Pos(-200, 0, 60) * Box(200, 400, 100))
    asm, cfg, _ = variant(built, replace={"deck": short})
    assert any("does not touch anchor_rear" in f.message for f in gate("CONT", built, asm, cfg))
    assert any(f.where == "anchor_rear" and "does not touch" in f.message for f in gate("MATE", built, asm, cfg))


def test_deck_that_does_not_touch_a_shelf_fails(built):
    asm, cfg, _ = variant(built, replace={"deck": deck_with(built, z=0.5)})
    assert any("does not touch anchor_front" in f.message for f in gate("CONT", built, asm, cfg))
    assert any("bottom z" in f.message for f in gate("MATE", built, asm, cfg))


def test_round_rear_hole_blocks_the_span_tolerance(built):
    """Without the rear slots, a rear stud 1 mm off its nominal position blocks the deck path."""
    asm, cfg, _ = variant(built, {"span_tol": 0.0})
    cfg_tol = {**cfg, "span_tol": 1.0}
    assert any("hits ref_stud_r" in f.message for f in gate("PATH", built, asm, cfg_tol))


def test_fixed_part_over_the_deck_blocks_the_path(built):
    """A fixed chassis part 3 mm above the deck top: no overlap now, but the deck hits it when it lifts."""
    _, cfg, _, comp = built
    z = comp["chassis"].shelf_top_z + cfg["deck_t"]
    bar = Pos(0, 0, z + 4) * Box(10, 30, 2)
    asm, cfg, _ = variant(built, extra={"ref_chassis_bar": bar})
    assert checks.interference(checks.parts(asm)) == []
    assert any("ref_chassis_bar" in f.message for f in gate("PATH", built, asm, cfg))


def test_small_top_washer_over_the_pocket_fails(built):
    """An M4 fender washer (OD 12): its outer ring lies over the stud-nut pocket, not on solid deck."""
    small = dataclasses.replace(built[3]["lock.deck"], top_washer_od=12.0, top_washer_t=1.1)
    asm, cfg, lk = variant(built, lock=small)
    assert any("not on solid material" in f.message for f in gate("LOCK", built, asm, cfg, lk))


def test_top_washer_with_more_play_fails(built):
    """The same 15 mm washer with a 6.4 mm hole (1.2 mm play on the M4 bolt): at the worst side its ring is over the
    rear pocket."""
    loose = dataclasses.replace(built[3]["lock.deck"], top_washer_id=6.4)
    asm, cfg, lk = variant(built, lock=loose)
    errs = gate("LOCK", built, asm, cfg, lk)
    assert any("not on solid material" in f.message and "stud r" in f.where for f in errs)
