"""Rangefinder seat (issue #35), feature front-shelf: the front anchor shelf goes on along +X by the minimum. The rear
anchor stays the plain anchor. MECH-ANCHOR still compares both anchors with the owner STL."""

import pytest
from build123d import Box, Pos
from suites.anchor_extension import AnchorExtensionSuite

from rccar_mech import frame_gates, models
from rccar_mech.models import frame_rev3 as model
from rccar_mech.parts import anchor as anchor_part


@pytest.fixture(scope="module")
def extension_subject():
    cfg = models.config("frame_rev3")
    facts, comp = model.resolve(cfg)
    asm = model.assemble_all(comp, cfg, facts)
    d = model.stud_hole_d(comp["lock.deck"], facts["print.toml"])
    return asm, comp, cfg, model.seat_layout(comp, cfg), d


class TestFrontShelfExtension(AnchorExtensionSuite):
    extended = "front"
    untouched = "rear"


def anchor_errors(subject, asm):
    _, comp, cfg, _, d = subject
    return frame_gates.anchor_findings(asm, comp["chassis"], cfg, d)


def with_part(subject, label, part):
    asm = subject[0]
    parts = [p for p in asm.children if p.label != label]
    part.label = label
    from build123d import Compound

    return Compound(children=[*parts, part])


def test_extended_anchor_passes_mech_anchor(extension_subject):
    assert anchor_errors(extension_subject, extension_subject[0]) == []


def test_extension_below_the_shelf_fails(extension_subject):
    """A rib under the extension (it grows in -Z, where the chassis is)."""
    _, comp, _, seat, _ = extension_subject
    ch = comp["chassis"]
    front = frame_gates.by_label(extension_subject[0])["anchor_front"]
    rib = Pos(seat.face + 6, 0, ch.shelf_top_z - ch.anchor.shelf_t - 1) * Box(4, 10, 2)
    errs = anchor_errors(extension_subject, with_part(extension_subject, "anchor_front", front + rib))
    assert any("below the shelf" in f.message for f in errs)


def test_material_on_the_rear_anchor_shelf_fails(extension_subject):
    """Only the anchor of the seat (rf_end) may carry parts above its shelf top."""
    _, comp, cfg, _, d = extension_subject
    ch = comp["chassis"]
    rear = anchor_part.anchor(ch, cfg, d, anchor_part.ENDS["rear"])
    block = Pos(-120, 0, ch.shelf_top_z + 1) * Box(3, 10, 2)
    errs = anchor_errors(extension_subject, with_part(extension_subject, "anchor_rear", rear + block))
    assert any(f.where == "anchor_rear" and "above the shelf top" in f.message for f in errs)
