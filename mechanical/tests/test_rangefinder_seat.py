"""Rangefinder seat (issue #35), feature rf-seat: the canal tab, the rear stop and the front lip on the front anchor
(MECH-SEAT), and the free beams (MECH-BEAM)."""

from types import SimpleNamespace

import pytest
from suites.sensor_seat import BeamSuite, SensorSeatSuite

from rccar_mech import models, rangefinder_gates
from rccar_mech.models import frame_rev3 as model


@pytest.fixture(scope="module")
def seat_subject():
    cfg = models.config("frame_rev3")
    facts, comp = model.resolve(cfg)
    g = SimpleNamespace(
        seat_parts=rangefinder_gates.seat_parts,
        seat_findings=rangefinder_gates.seat_findings,
        beam_findings=rangefinder_gates.beam_findings,
        rebuild=lambda c: model.assemble_all(comp, c, facts),
    )
    return model.assemble_all(comp, cfg, facts), comp, cfg, model.seat_layout(comp, cfg), g


class TestRangefinderSeat(SensorSeatSuite):
    pass


class TestRangefinderBeam(BeamSuite):
    pass


def test_body_reference_has_the_canals_and_the_header(seat_subject):
    """The reference body: 21.2 deep, the header tab on the left side, the canals cut into the top and bottom."""
    asm, comp, _, seat, _ = seat_subject
    rf = comp["rangefinder"]
    body = rangefinder_gates.body_box(asm)
    assert (body.min.X, body.max.X) == pytest.approx((seat.x_back, seat.x_front))
    assert body.max.Y == pytest.approx(rf.body_y / 2 + rf.header_out)
    assert body.min.Y == pytest.approx(-rf.body_y / 2)
    ref = next(p for p in asm.children if p.label == "ref_rangefinder")
    box = rf.depth_x * rf.body_y * rf.height_z
    assert ref.volume < box + rf.header_out * rf.header_h * (rf.header_x1 - rf.header_x0)
