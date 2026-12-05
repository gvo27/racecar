"""Rev3 components: contracts, facts against their sources, bolt length, STL tolerance."""

import math

import pytest
import trimesh
from bd_warehouse.fastener import CounterSunkScrew, HexHeadScrew, HexNut, PlainWasher
from build123d import Cylinder

from rccar_mech import components, export, gates, params

ALL = {
    "lock.deck": "m4_stud_wing",
    "screw.lidar": "m3_csk_insert",
    "sensor.lidar": "slamtec_mapper",
    "chassis": "tt02_owner_anchors",
    "board.power": "pcb_rev3",
    "board.compute": "pi5",
    "connector.cable": "jst_xh",
    "connector.usb_eth": "usb_a_rj45",
}


@pytest.fixture(scope="module")
def facts():
    return {n: params.load_facts(params.config_path(n)) for n in ("hardware.toml", "print.toml")}


@pytest.fixture(scope="module")
def comp(facts):
    return components.COMPONENTS.resolve(ALL, facts)


def test_each_component_meets_its_contract(comp):
    assert set(comp) == set(ALL)


def test_lidar_facts_equal_the_datasheet(comp):
    """Values typed from DS-15871 rev 1.1 page 13, figure 5-1."""
    s = comp["sensor.lidar"]
    assert (s.body, s.height, s.window_z0, s.window_z1) == (56.99, 74.90, 43.40, 74.90)
    assert (s.ear_hole, s.ear_csk_d, s.ear_spacing) == (3.20, 6.7, 67.11)


def test_lidar_mount_is_the_ears_not_the_bottom_holes(facts, comp):
    m = facts["hardware.toml"]["mapper"]
    assert m["bottom_m3_spacing"] == 24.0
    assert comp["sensor.lidar"].ear_spacing != m["bottom_m3_spacing"]
    assert "mapper_ears" in params.assumed(facts["hardware.toml"])


def test_m4_lock_comes_from_bd_warehouse(facts, comp):
    """Bolt, nut, head washer and top washer from bd_warehouse; the DIN 433 stud washer from the facts."""
    lk = comp["lock.deck"]
    dl = facts["hardware.toml"]["deck_lock"]
    screw = HexHeadScrew("M4-0.7", 20, "iso4017", simple=True).screw_data
    nut = HexNut("M4-0.7", "iso4032", simple=True).nut_data
    head = PlainWasher("M4", "iso7089").washer_data
    top = PlainWasher("M5", "iso7093").washer_data
    assert (lk.head_k, lk.head_s) == (screw["k"], screw["s"])
    assert (lk.nut_m, lk.nut_s) == (nut["m"], nut["s"])
    assert dl["stud_washer"] == "din433"
    assert (lk.washer_id, lk.washer_od, lk.washer_t) == (
        dl["stud_washer_d1"],
        dl["stud_washer_d2"],
        dl["stud_washer_h"],
    )
    assert (lk.head_washer_od, lk.head_washer_t) == (head["d2"], head["h"])
    assert (lk.top_washer_id, lk.top_washer_od, lk.top_washer_t) == (top["d1"], top["d2"], top["h"])
    assert (lk.thread_d, lk.pitch) == (4.0, 0.7)
    assert lk.clear_d > lk.thread_d


def test_wing_nut_is_an_assumed_envelope(facts, comp):
    assert "deck_lock" in params.assumed(facts["hardware.toml"])
    lk = comp["lock.deck"]
    assert lk.wing_span > lk.washer_od and lk.wing_h > lk.wing_m


def test_bolt_length_is_a_store_length(comp):
    lk = comp["lock.deck"]
    # grip 4 + 6.5 + 0.9 = 11.4; + wing_m 4.6 + 2 x 0.7 = 17.4 -> 20
    assert lk.min_length(11.4) == pytest.approx(17.4)
    assert lk.length(11.4) == 20.0
    assert lk.length(max(lk.lengths)) is None


def test_lidar_screw_from_facts_and_bd_warehouse(facts, comp):
    sc = comp["screw.lidar"]
    ls = facts["hardware.toml"]["lidar_screw"]
    data = CounterSunkScrew(ls["thread"], 10, "iso10642", simple=True).screw_data
    assert (sc.thread_d, sc.head_d, sc.head_k) == (3.0, data["dk"], data["k"])
    assert set(sc.lengths) <= set(ls["lengths"]) and sc.lengths
    assert "lidar_screw" in params.assumed(facts["hardware.toml"])


def test_jst_xh_4_pin_housing(comp):
    """XHP-4: C = 12.3 mm, depth 5.7 mm (JST XH catalog page 96)."""
    p = comp["connector.cable"]
    assert (p.width, p.thickness) == pytest.approx((12.3, 5.7))


def test_usb_eth_plug_is_the_envelope_of_both(facts, comp):
    hw = facts["hardware.toml"]
    p = comp["connector.usb_eth"]
    for t in ("plug_usb_a", "plug_rj45"):
        assert p.width >= hw[t]["width"] and p.thickness >= hw[t]["thickness"]


def test_boards_from_their_sources(comp):
    pcb, pi = comp["board.power"], comp["board.compute"]
    assert (pcb.width, pcb.length) == pytest.approx((66.0, 140.0))
    assert len(pcb.holes) == 4
    assert (pi.width, pi.length) == (56.0, 85.0)
    xs = sorted({round(x, 3) for x, _, _ in pi.holes})
    ys = sorted({round(y, 3) for _, y, _ in pi.holes})
    assert (xs[1] - xs[0], ys[1] - ys[0]) == pytest.approx((49.0, 58.0))


def test_chassis_anchor_from_the_owner_stl_facts(comp):
    c = comp["chassis"]
    assert c.span == 268.0
    a = c.anchor
    assert (a.shelf_x, a.shelf_y, a.shelf_t, a.hole_d, 2 * a.hole_x, a.hole_z) == (80.0, 30.0, 4.0, 5.0, 66.0, -9.0)


def test_unknown_component_name():
    with pytest.raises(gates.GateError):
        components.COMPONENTS.resolve({"lock.deck": "m6_stud_wing"}, {})


def _max_deviation(tmp_path, tol, r):
    path = tmp_path / f"cyl_{tol}_{r}.stl"
    export.write_stl(Cylinder(r, 10), path, tol)
    m = trimesh.load(str(path), force="mesh")
    side = [c for c, n in zip(m.triangles_center, m.face_normals, strict=True) if abs(n[2]) < 0.5]
    return max(r - math.hypot(c[0], c[1]) for c in side)


def test_smaller_stl_tolerance_reduces_the_deviation(tmp_path):
    """At the pinned build123d, through export.write_stl: on a large radius the linear tolerance controls the chord
    error. On a small radius the angular tolerance (export.STL_ANGULAR) controls it, so the linear value has no effect
    there (found 2026-12-01 with a 10 mm radius)."""
    coarse, fine = _max_deviation(tmp_path, 0.1, 60.0), _max_deviation(tmp_path, 0.01, 60.0)
    assert fine < coarse
    assert fine <= 0.01
    assert _max_deviation(tmp_path, 0.1, 10.0) == pytest.approx(_max_deviation(tmp_path, 0.01, 10.0))
