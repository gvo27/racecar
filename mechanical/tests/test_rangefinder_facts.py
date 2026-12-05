"""Rangefinder seat (issue #35): the rangefinder and latch bolt components read their facts. Datasheet page 1 values
are confirmed; the values scaled from the page 1 figure are assumed, with a range."""

import pathlib
import re

import pytest
from bd_warehouse.fastener import HexHeadScrew, HexNut

from rccar_mech import components, params

ROLES = {"rangefinder": "rangefinder", "bolt.latch": "m3_through"}


@pytest.fixture(scope="module")
def facts():
    return {n: params.load_facts(params.config_path(n)) for n in ("hardware.toml", "print.toml")}


@pytest.fixture(scope="module")
def comp(facts):
    return components.COMPONENTS.resolve(ROLES, facts)


def test_body_facts_equal_the_datasheet(comp):
    """Typed from the datasheet page 1 table: 52.17, 44.98, 10.6, 24.03, 18, 21.35, 21.2 mm; 14.9 mm aperture,
    4.77 degrees beam divergence, 14.6 g."""
    r = comp["rangefinder"]
    assert (r.overall_y, r.body_y, r.header_h, r.height_z, r.lens_d, r.lens_pitch, r.depth_x) == (
        52.17,
        44.98,
        10.6,
        24.03,
        18.0,
        21.35,
        21.2,
    )
    assert (r.aperture_d, r.divergence_deg, r.mass_g) == (14.9, 4.77, 14.6)
    assert r.header_out == pytest.approx(52.17 - 44.98)


def test_figure_values_are_assumed_with_ranges(facts, comp):
    hw = facts["hardware.toml"]
    assert "rangefinder_fit" in params.assumed(hw)
    fit = hw["rangefinder_fit"]
    for key in ("header_x0", "header_t", "canal_len", "canal_d", "canal_w_top", "canal_w_bottom"):
        lo, hi = fit[f"{key}_range"]
        assert lo <= fit[key] <= hi, key
    r = comp["rangefinder"]
    assert 0 < r.header_x0 < r.header_x1 < r.depth_x
    assert r.header_x1 - r.header_x0 == pytest.approx(1.6)
    assert 0 < r.canal_len < r.depth_x and r.canal_w_bottom < r.canal_w_top


def test_canal_width_at_a_depth(comp):
    """The V canal: the width falls from the top width at the face to the bottom width at the full depth."""
    r = comp["rangefinder"]
    assert r.canal_width_at(0.0) == pytest.approx(r.canal_w_top)
    assert r.canal_width_at(r.canal_d) == pytest.approx(r.canal_w_bottom)
    assert r.canal_w_bottom < r.canal_width_at(1.5) < r.canal_w_top


def test_latch_bolt_from_bd_warehouse(facts, comp):
    b = comp["bolt.latch"]
    lb = facts["hardware.toml"]["latch_bolt"]
    screw = HexHeadScrew(lb["thread"], 10, "iso4017", simple=True).screw_data
    nut = HexNut(lb["thread"], "iso4032", simple=True).nut_data
    assert (b.thread_d, b.pitch) == (3.0, 0.5)
    assert (b.head_s, b.head_k) == (screw["s"], screw["k"])
    assert (b.nut_m, b.nut_s) == (nut["m"], nut["s"])
    assert b.clear_d > b.thread_d
    assert "latch_bolt" in params.assumed(facts["hardware.toml"])


def test_latch_bolt_length_is_a_store_length(comp):
    b = comp["bolt.latch"]
    # grip 3 + 4 = 7; + nut 2.4 + 2 x 0.5 = 10.4 -> the next store length
    need = 7.0 + b.nut_m + 2 * b.pitch
    assert b.min_length(7.0) == pytest.approx(need)
    assert b.length(7.0) == min(x for x in b.lengths if x >= need)
    assert b.length(max(b.lengths)) is None


def test_no_model_name_in_code_or_facts():
    """Name rule (.claude/rules/rangefinder.md): code and facts use "rangefinder", not the model name. A path to the
    datasheet files is permitted (file paths are out of the scope of the writing rules)."""
    root = pathlib.Path(__file__).resolve().parents[1]
    files = [*root.glob("src/**/*.py"), *root.glob("config/*.toml"), *root.glob("src/*/config/*.toml")]

    def text(f):
        return re.sub(r"docs/datasheets/[^\"\n]*", "", f.read_text()).lower()

    bad = [str(f) for f in files if any(n in text(f) for n in ("lidar-lite", "lidar_lite", "garmin"))]
    assert bad == []
