"""Rangefinder seat (issue #35), feature rf-seat: the canal tab, the rear stop and the front lip on the front anchor
(MECH-SEAT), and the free beams (MECH-BEAM)."""

from types import SimpleNamespace

import pytest
from suites.sensor_seat import BeamSuite, SeatBadCasesSuite, SeatPartsSuite, SensorSeatSuite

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


class TestRangefinderSeatParts(SeatPartsSuite):
    pass


class TestRangefinderSeatBadCases(SeatBadCasesSuite):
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


def test_both_canals_are_open_along_the_canal_length(seat_subject):
    """The body has no material in either canal over the canal length (a cutter extruded the wrong way, 2026-12-03:
    the top canal was cut behind the body and the latch tab overlapped the body)."""
    from build123d import Box, Pos

    from rccar_mech import checks

    asm, comp, _, seat, _ = seat_subject
    rf, ch = comp["rangefinder"], comp["chassis"]
    ref = next(p for p in asm.children if p.label == "ref_rangefinder")
    x0 = seat.x_front - rf.canal_len
    for z in (ch.shelf_top_z + 0.5, ch.shelf_top_z + rf.height_z - 0.5):
        probe = Pos((x0 + seat.x_front) / 2, 0, z) * Box(rf.canal_len - 0.2, rf.canal_w_bottom - 0.2, 0.8)
        assert checks.overlap(ref, probe) <= checks.VOL_TOL
