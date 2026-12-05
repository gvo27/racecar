"""Frame rev3: the anchor-to-chassis washers (DIN 433 M4, owner 2026-12-03) on the front and the rear anchor."""

import pytest
from suites.washer_clearance import WasherClearanceSuite

from rccar_mech import models
from rccar_mech.models import frame_rev3 as model


@pytest.fixture(scope="module")
def washer_subject():
    cfg = models.config("frame_rev3")
    facts, comp = model.resolve(cfg)
    asm = model.assemble(comp["chassis"], comp["lock.deck"], cfg, facts["print.toml"])
    owner_top = facts["hardware.toml"]["anchor_height"]["shelf_top_z"]
    return asm, comp["chassis"], comp["lock.deck"], cfg, owner_top


def test_chassis_washer_is_din433(washer_subject):
    """Owner 2026-12-03: the small DIN 433 M4 washer (8 mm), the same type as the stud washer."""
    chassis = washer_subject[1]
    assert (chassis.bolt_washer_od, chassis.bolt_washer_t) == (8.0, 0.5)


class TestFrontAnchorWasher(WasherClearanceSuite):
    anchor = "front"
    expected_raise = 1.0  # -9.0 + 8.0 / 2 + 2.0 + 4.0


class TestRearAnchorWasher(WasherClearanceSuite):
    anchor = "rear"
    expected_raise = 1.0
