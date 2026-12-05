"""Rangefinder seat (issue #35), feature rf-integration: the labeled iso view for the owner check carries the
layout values (extension, deck gap, header gap, lip, preload) of the model, not typed numbers."""

import pytest

from rccar_mech import models, render
from rccar_mech.models import frame_rev3 as model


@pytest.fixture(scope="module")
def view():
    cfg = models.config("frame_rev3")
    facts, comp = model.resolve(cfg)
    asm = model.assemble_all(comp, cfg, facts)
    views = {v.name: v for v in model.dimension_views(asm, cfg)}
    return views, comp, cfg


def test_rangefinder_view_exists(view):
    views, _, _ = view
    assert {"anchor_washer", "rangefinder"} <= set(views)
    v = views["rangefinder"]
    labels = {p.label for p in v.shape.children}
    assert {"anchor_front", "latch", "ref_rangefinder"} <= labels


def test_labels_carry_the_layout_values(view):
    views, comp, cfg = view
    seat = model.seat_layout(comp, cfg)
    texts = " | ".join(d.text for d in views["rangefinder"].dims)
    assert f"extension {seat.extension:.1f}" in texts
    assert f"{seat.stop_x0 - seat.deck_end:.1f}" in texts
    assert f"header gap {cfg['latch_header_gap']:.1f}" in texts
    assert f"lip {cfg['rf_lip_h']:.1f}" in texts
    assert f"preload {cfg['latch_preload']:.1f}" in texts
    assert f"tab {cfg['rf_tab_l']:.2f} x {cfg['rf_tab_w']:.2f} x {cfg['rf_tab_h']:.1f}" in texts


def test_each_dimension_has_a_length(view):
    views, _, _ = view
    for p in render.project_dims(views["rangefinder"].dims, views["rangefinder"].eye):
        a, b = p["line"]
        assert sum((a - b) ** 2) ** 0.5 > 1e-3, p["text"]
