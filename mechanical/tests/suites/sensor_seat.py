"""Suite: a sensor seat printed on a shelf: a tab in the sensor canal, a rear stop and a low front lip (owner
2026-12-03, rangefinder). The gate measures the seat parts on the model, so each bad case changes the geometry.

Bind it with a subclass and a fixture `seat_subject` that gives (assembly, components, design file, seat layout,
gate module). The gate module has `seat_findings(asm, comp, cfg)` and `beam_findings(asm, comp, cfg)`.
"""

import copy

import pytest
from build123d import Box, Compound, Pos


class SensorSeatSuite:
    anchor = "anchor_front"

    def with_anchor_change(self, subject, add=None, cut=None):
        asm = subject[0]
        out = []
        for p in asm.children:
            q = copy.copy(p)
            q.label, q.color = p.label, p.color
            if p.label == self.anchor:
                if add is not None:
                    q = q + add
                if cut is not None:
                    q = q - cut
                q.label, q.color = p.label, p.color
            out.append(q)
        return Compound(children=out)

    def test_seat_passes(self, seat_subject):
        asm, comp, cfg, _, g = seat_subject
        assert g.seat_findings(asm, comp, cfg) == []

    def test_seat_parts_are_measured(self, seat_subject):
        """The gate finds the tab, the stop and the lip on the anchor and gives their boxes."""
        asm, comp, cfg, seat, g = seat_subject
        found = {k: v.bounding_box() for k, v in g.seat_parts(asm, comp, cfg).items()}
        assert set(found) == {"tab", "stop", "lip"}
        assert found["stop"].max.X == pytest.approx(seat.stop_x1)
        assert found["lip"].min.X == pytest.approx(seat.lip_x0)
        assert found["tab"].size.X == pytest.approx(cfg["rf_tab_l"])

    def test_tab_fits_the_canal_and_stops_forward_motion(self, seat_subject):
        """Tab rear face just ahead of the canal end: the sensor cannot slide forward more than the gap."""
        asm, comp, cfg, seat, g = seat_subject
        rf = comp["rangefinder"]
        tab = g.seat_parts(asm, comp, cfg)["tab"].bounding_box()
        canal_end = seat.x_front - rf.canal_len
        assert tab.min.X - canal_end == pytest.approx(cfg["rf_tab_end_gap"])
        assert tab.max.X <= seat.x_front
        assert tab.size.Z == pytest.approx(cfg["rf_tab_h"]) and tab.size.Y == pytest.approx(cfg["rf_tab_w"])
        assert rf.canal_width_at(cfg["rf_tab_h"]) >= cfg["rf_tab_w"] + 2 * cfg["rf_tab_side_gap"]

    def test_wide_tab_fails(self, seat_subject):
        _, comp, cfg, _, g = seat_subject
        rf = comp["rangefinder"]
        wide = {**cfg, "rf_tab_w": rf.canal_width_at(cfg["rf_tab_h"]) - cfg["rf_tab_side_gap"]}
        errs = g.seat_findings(g.rebuild(wide), comp, wide)
        assert any("canal" in f.message for f in errs)

    def test_tab_off_center_fails(self, seat_subject):
        """A tab 2 mm off the canal axis touches the canal wall."""
        asm, comp, cfg, _, g = seat_subject
        tab = g.seat_parts(asm, comp, cfg)["tab"].bounding_box()
        z0 = tab.min.Z
        cut = Pos(tab.center().X, 0, z0 + 25) * Box(tab.size.X + 0.2, tab.size.Y + 0.2, 50)
        moved = Pos(tab.center().X, 2.0, z0 + tab.size.Z / 2) * Box(tab.size.X, tab.size.Y, tab.size.Z)
        errs = g.seat_findings(self.with_anchor_change(seat_subject, add=moved, cut=cut), comp, cfg)
        assert any("tab" in f.message for f in errs)

    def test_tall_lip_fails(self, seat_subject):
        """A lip up to the lens bottom blocks the lens."""
        _, comp, cfg, seat, g = seat_subject
        rf = comp["rangefinder"]
        ch = comp["chassis"]
        lens_bottom = (rf.height_z - rf.lens_d) / 2
        lip = Pos((seat.lip_x0 + seat.lip_x1) / 2, 0, ch.shelf_top_z + lens_bottom / 2) * Box(
            seat.lip_x1 - seat.lip_x0, rf.body_y, lens_bottom
        )
        errs = g.seat_findings(self.with_anchor_change(seat_subject, add=lip), comp, cfg)
        assert any("lip" in f.message for f in errs)

    def test_stop_into_the_sensor_fails(self, seat_subject):
        _, comp, cfg, seat, g = seat_subject
        ch = comp["chassis"]
        grow = Pos(seat.stop_x1 + 0.25, 0, ch.shelf_top_z + 1) * Box(0.5, 10, 2)
        errs = g.seat_findings(self.with_anchor_change(seat_subject, add=grow), comp, cfg)
        assert any("stop" in f.message for f in errs)

    def test_stop_near_the_deck_fails(self, seat_subject):
        _, comp, cfg, seat, g = seat_subject
        ch = comp["chassis"]
        x0 = seat.deck_end + cfg["rf_deck_gap"] - 1.0  # the stop grows to 1 mm less than the deck gap
        grow = Pos((x0 + seat.stop_x0) / 2, 0, ch.shelf_top_z + 1) * Box(seat.stop_x0 - x0 + 0.01, 10, 2)
        errs = g.seat_findings(self.with_anchor_change(seat_subject, add=grow), comp, cfg)
        assert any("deck" in f.message for f in errs)


class BeamSuite:
    """The beam cone of each lens (aperture, half the divergence) is free of all parts over its check length."""

    def test_beam_is_free(self, seat_subject):
        asm, comp, cfg, _, g = seat_subject
        assert g.beam_findings(asm, comp, cfg) == []

    def test_part_in_the_beam_fails(self, seat_subject):
        asm, comp, cfg, seat, g = seat_subject
        rf, ch = comp["rangefinder"], comp["chassis"]
        z = ch.shelf_top_z + rf.height_z / 2
        block = Pos(seat.x_front + 40, rf.lens_pitch / 2, z) * Box(5, 5, 5)
        block.label = "block"
        bad = Compound(children=[*[copy.copy(p) for p in asm.children], block])
        for p, q in zip(asm.children, bad.children, strict=False):
            q.label = p.label
        errs = g.beam_findings(bad, comp, cfg)
        assert any("block" in f.message or f.where == "block" for f in errs)


class SeatPartsSuite:
    """The seat gate reports a solid above the shelf that it does not know (it does not drop it)."""

    def test_unknown_solid_above_the_shelf_fails(self, seat_subject):
        _, comp, cfg, seat, g = seat_subject
        ch = comp["chassis"]
        block = Pos(seat.x_back + 2.0, 15.0, ch.shelf_top_z + 0.5) * Box(1.0, 1.0, 1.0)
        errs = g.seat_findings(SensorSeatSuite().with_anchor_change(seat_subject, add=block), comp, cfg)
        assert any("unknown solid" in f.message for f in errs)


class SeatBadCasesSuite:
    """More bad cases of the seat gate (mech-reviewer 2026-12-03). Each one changes the geometry, not the design
    file, because the gate compares the geometry with the design file values."""

    def run(self, seat_subject, add=None, cut=None):
        _, comp, cfg, _, g = seat_subject
        return g.seat_findings(SensorSeatSuite().with_anchor_change(seat_subject, add=add, cut=cut), comp, cfg)

    def tab(self, seat_subject):
        asm, comp, cfg, _, g = seat_subject
        return g.seat_parts(asm, comp, cfg)["tab"].bounding_box()

    def test_tab_without_fillet_fails(self, seat_subject):
        t = self.tab(seat_subject)
        sharp = Pos(t.center().X, t.center().Y, t.center().Z) * Box(t.size.X, t.size.Y, t.size.Z)
        assert any("fillet" in f.message for f in self.run(seat_subject, add=sharp))

    def test_tab_too_far_forward_fails(self, seat_subject):
        """A tab 0.5 mm further forward lets the sensor slide forward until the canal end meets it."""
        t = self.tab(seat_subject)
        c = t.center()
        cut = Pos(c.X, c.Y, c.Z) * Box(t.size.X + 0.02, t.size.Y + 0.2, t.size.Z)
        moved = Pos(c.X + 0.5, c.Y, c.Z) * Box(t.size.X, t.size.Y, t.size.Z)
        assert any("forward play" in f.message for f in self.run(seat_subject, add=moved, cut=cut))

    def test_tab_too_tall_fails(self, seat_subject):
        _, comp, _, _, _ = seat_subject
        t = self.tab(seat_subject)
        extra = comp["rangefinder"].canal_d - t.size.Z
        c = t.center()
        grow = Pos(c.X, c.Y, t.max.Z + extra / 2) * Box(t.size.X / 2, t.size.Y / 2, extra + 0.01)
        assert any("deep" in f.message for f in self.run(seat_subject, add=grow))

    def test_lip_on_the_lens_face_fails(self, seat_subject):
        _, comp, _, seat, _ = seat_subject
        ch = comp["chassis"]
        grow = Pos(seat.lip_x0 - 0.125, 0, ch.shelf_top_z + 1) * Box(0.25 + 0.01, 10, 2)
        assert any("from the lens face" in f.message for f in self.run(seat_subject, add=grow))
