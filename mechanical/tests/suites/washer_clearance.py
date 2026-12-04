"""Suite: the washer of each anchor-to-chassis bolt has radial room on the inner face of its leg.

Bind it with a subclass that sets `anchor` ("front" or "rear") and `expected_raise` (the shelf raise of the spec, mm),
and with a fixture `washer_subject` that gives (assembly, chassis, lock, design file, owner shelf top z).
"""

import dataclasses

import pytest
from build123d import Compound

from rccar_mech import frame_gates
from rccar_mech.parts import anchor as anchor_part


class WasherClearanceSuite:
    anchor: str
    expected_raise: float

    def findings(self, asm, chassis, lock, cfg):
        where = f"anchor_{self.anchor}"
        return [f for f in frame_gates.washer_fits(asm, chassis, lock, cfg) if f.where.startswith(where)]

    def test_washer_has_room_on_the_leg_face(self, washer_subject):
        asm, chassis, lock, cfg, _ = washer_subject
        assert self.findings(asm, chassis, lock, cfg) == []

    def test_shelf_raise_is_the_minimum_for_the_margin(self, washer_subject):
        """raise = washer top (hole + OD/2) + margin, up to the owner shelf underside."""
        _, chassis, _, _, _ = washer_subject
        o = chassis.owner_anchor
        need = max(0.0, o.hole_z + chassis.bolt_washer_od / 2 + chassis.washer_margin + o.shelf_t)
        assert chassis.shelf_raise == pytest.approx(need)
        assert chassis.shelf_raise == pytest.approx(self.expected_raise)

    def test_legs_do_not_grow_in_minus_z(self, washer_subject):
        """The legs end where the owner legs end: no material lower than the owner anchor (chassis conflict)."""
        asm, chassis, _, _, owner_top = washer_subject
        assert chassis.leg_extra == 0.0
        part = frame_gates.by_label(asm)[f"anchor_{self.anchor}"]
        assert part.bounding_box().min.Z == pytest.approx(owner_top - chassis.owner_anchor.depth)

    def test_larger_washer_fails(self, washer_subject):
        """A washer 0.4 mm larger than the spec with the same anchor: its margin reaches the shelf underside."""
        asm, chassis, lock, cfg, _ = washer_subject
        big = dataclasses.replace(chassis, bolt_washer_od=chassis.bolt_washer_od + 0.4)
        errs = self.findings(asm, big, lock, cfg)
        assert len(errs) == 2 and all("not on the leg face" in f.message for f in errs)

    def test_unraised_anchor_fails(self, washer_subject):
        """The same washer on the anchor without the shelf raise."""
        _, chassis, lock, cfg, _ = washer_subject
        flat = dataclasses.replace(
            chassis, anchor=chassis.owner_anchor, shelf_top_z=chassis.shelf_top_z - chassis.shelf_raise, shelf_raise=0.0
        )
        end = anchor_part.ends(cfg)[self.anchor]
        part = anchor_part.pose(flat, end) * anchor_part.base(flat.anchor)
        part.label = f"anchor_{self.anchor}"
        errs = self.findings(Compound(children=[part]), flat, lock, cfg)
        assert len(errs) == 2
