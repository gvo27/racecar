"""Rangefinder seat (issue #35), feature rf-latch: the bolted latch over the rangefinder (MECH-LATCH)."""

from types import SimpleNamespace

import pytest
from suites.latch import LatchSuite

from rccar_mech import frame_gates, models, rangefinder_gates
from rccar_mech.models import frame_rev3 as model


@pytest.fixture(scope="module")
def latch_subject():
    cfg = models.config("frame_rev3")
    facts, comp = model.resolve(cfg)
    strain_max = facts["print.toml"]["material"]["snap_strain_max"]
    g = SimpleNamespace(
        latch_findings=lambda a, c, k: rangefinder_gates.latch_findings(a, c, k, strain_max),
        strain_max=strain_max,
        latch_measures=rangefinder_gates.latch_measures,
        removal_path=frame_gates.removal_path,
        rebuild=lambda c: model.assemble_all(comp, c, facts),
    )
    return model.assemble_all(comp, cfg, facts), comp, cfg, g


class TestRangefinderLatch(LatchSuite):
    pass
