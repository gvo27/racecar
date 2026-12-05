"""Shared fixtures of the library tests and the design tests. The full frame_rev3 build (deck, payload, holes,
labels) takes seconds: build it once."""

import pytest

from frame_rev3 import frame_rev3 as model
from rccar_mech import models


@pytest.fixture(scope="session")
def frame_rev3_full():
    """(assembly, design file, facts, components) of frame_rev3 with the payload. Do not change these objects:
    a test that needs other values makes a copy."""
    cfg = models.config("frame_rev3")
    facts, comp = model.resolve(cfg)
    return model.build(cfg), cfg, facts, comp
