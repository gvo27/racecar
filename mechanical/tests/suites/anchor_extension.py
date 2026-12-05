"""Suite: a shelf extension of one anchor along the car (owner 2026-12-03: only along +X, by the minimum, the anchor
footprint does not change in Y or Z, the other anchor is untouched).

Bind it with a subclass that sets `extended` and `untouched` (anchor names, for example "front" and "rear"), and with
a fixture `extension_subject` that gives (assembly, components, design file, seat layout, stud hole diameter).
"""

import pytest
from build123d import Box, Pos

from rccar_mech import checks, frame_gates
from rccar_mech.parts import anchor as anchor_part
from rccar_mech.parts import rangefinder as rf_part


class AnchorExtensionSuite:
    extended: str
    untouched: str

    def parts(self, subject):
        return frame_gates.by_label(subject[0])

    def plain(self, subject, name):
        """The anchor without the extension (the washer raise only)."""
        _, comp, cfg, _, d = subject
        return anchor_part.anchor(comp["chassis"], cfg, d, anchor_part.ENDS[name])

    def test_footprint_does_not_change_in_y_and_z(self, extension_subject):
        got = self.parts(extension_subject)[f"anchor_{self.extended}"].bounding_box()
        ref = self.plain(extension_subject, self.extended).bounding_box()
        assert (got.min.Y, got.max.Y) == pytest.approx((ref.min.Y, ref.max.Y))
        assert got.min.Z == pytest.approx(ref.min.Z)

    def test_extension_is_only_along_plus_x(self, extension_subject):
        """Past the chassis face: nothing below the shelf, and the anchor grows only at its outer end."""
        _, comp, _, seat, _ = extension_subject
        ch = comp["chassis"]
        part = self.parts(extension_subject)[f"anchor_{self.extended}"]
        ref = self.plain(extension_subject, self.extended).bounding_box()
        b = part.bounding_box()
        assert b.min.X == pytest.approx(ref.min.X)
        assert b.max.X == pytest.approx(seat.shelf_front)
        below = Pos(seat.face + 50, 0, ch.shelf_top_z - ch.anchor.shelf_t - 50) * Box(100, 200, 100)
        assert checks.overlap(part, below) <= checks.VOL_TOL

    def test_extension_is_the_shortest(self, extension_subject):
        """The rangefinder sits at the larger of the two limits: the deck gap with the rear stop, and the hand zone of
        the front wing nuts. A body 1 mm further back is in the hand zone or too near the deck."""
        _, comp, cfg, seat, _ = extension_subject
        rf, lock, ch = comp["rangefinder"], comp["lock.deck"], comp["chassis"]
        assert seat.x_back == pytest.approx(max(seat.by_deck, seat.by_hand))
        assert seat.extension == pytest.approx(seat.x_back + rf.depth_x + cfg["rf_fit"] + cfg["rf_lip_t"] - seat.face)
        z_top = ch.shelf_top_z + cfg["deck_t"]
        zones = [frame_gates.hand_zone(lock, x, y, z_top) for x, y in anchor_part.studs_car(cfg) if x > 0]

        def body(x_back):
            return Pos(x_back + rf.depth_x / 2, 0, ch.shelf_top_z + rf.height_z / 2) * Box(
                rf.depth_x, rf.body_y, rf.height_z
            )

        if seat.by_hand >= seat.by_deck:
            assert all(checks.overlap(body(seat.x_back), z) <= checks.VOL_TOL for z in zones)
            assert any(checks.overlap(body(seat.x_back - 1.0), z) > checks.VOL_TOL for z in zones)
        else:
            assert seat.stop_x0 - seat.deck_end == pytest.approx(cfg["rf_deck_gap"])

    def test_deck_end_gap(self, extension_subject):
        _, _, cfg, seat, _ = extension_subject
        deck = self.parts(extension_subject)["deck"].bounding_box()
        assert seat.stop_x0 - deck.max.X >= cfg["rf_deck_gap"] - 1e-9

    def test_other_anchor_is_untouched(self, extension_subject):
        """The untouched anchor is the plain anchor (owner anchor + washer raise), no more and no less."""
        part = self.parts(extension_subject)[f"anchor_{self.untouched}"]
        ref = self.plain(extension_subject, self.untouched)
        assert checks._volume(part - ref) + checks._volume(ref - part) <= checks.VOL_TOL

    def test_shorter_extension_is_not_the_layout(self, extension_subject):
        """The shelf extension shape follows the layout: its length along the car is the extension."""
        _, comp, _, seat, _ = extension_subject
        ext = rf_part.shelf_extension(comp["chassis"], seat)
        b = ext.bounding_box()
        assert b.size.Y == pytest.approx(seat.extension)
        assert (b.size.X, b.size.Z) == pytest.approx((comp["chassis"].anchor.shelf_x, comp["chassis"].anchor.shelf_t))
