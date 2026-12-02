"""Frame rev3: the boards and the lidar on the deck (MECH-MOUNT, MECH-FOV, MECH-CONT for the payload)."""

import dataclasses
import math

import pytest
from build123d import Box, Pos

from rccar_mech import checks, frame_gates, kicad, params
from rccar_mech.models import frame_rev3 as model
from rccar_mech.parts import payload


@pytest.fixture(scope="module")
def built(frame_rev3_full):
    return frame_rev3_full


def variant(built, replace=None, extra=None, comp_change=None):
    _, cfg, facts, comp = built
    comp = {**comp, **(comp_change or {})}
    return model.assemble_all(comp, cfg, facts, replace, extra)


def fov(built, asm):
    _, cfg, _, comp = built
    return frame_gates.fov(asm, comp["sensor.lidar"], comp["chassis"], cfg)


def mount(built, asm):
    _, cfg, facts, comp = built
    return frame_gates.mounts(asm, cfg, comp, facts["print.toml"], facts["hardware.toml"])


def band_z(built):
    _, cfg, _, comp = built
    return comp["chassis"].shelf_top_z + cfg["deck_t"] + comp["sensor.lidar"].window_z0


def test_payload_passes(built):
    asm = built[0]
    assert mount(built, asm) == []
    assert fov(built, asm) == []
    assert frame_gates.continuity(asm, built[1]) == []
    assert checks.interference(checks.parts(asm)) == []


def test_lock_and_path_pass_with_the_payload(built):
    """The deck with standoffs: the lock gates find the plate top, not a standoff top."""
    asm, cfg, facts, comp = built
    ch, lk, pr = comp["chassis"], comp["lock.deck"], facts["print.toml"]
    assert frame_gates.lock_on_deck(asm, ch, lk, cfg, pr) == []
    assert frame_gates.mate(asm, ch, lk, cfg, pr) == []
    assert frame_gates.removal_path(asm, cfg) == []


def test_board_holes_come_from_the_kicad_file(built):
    _, cfg, facts, comp = built
    board = kicad.read_board(params.repo_path(facts["hardware.toml"]["pcb_rev3"]["board"]))
    pts = payload.mount_points(comp["board.power"], cfg["pcb_x"], cfg["pcb_y"], cfg["pcb_rot"])
    want = sorted((round(cfg["pcb_x"] + h.x, 3), round(cfg["pcb_y"] + h.y, 3)) for h in board.holes)
    assert cfg["pcb_rot"] == 0.0
    assert sorted((round(x, 3), round(y, 3)) for x, y, _ in pts) == want


def test_lidar_ear_holes_are_67_11_apart(built):
    _, cfg, _, comp = built
    (x1, y1), (x2, y2) = payload.lidar_ear_points(
        comp["sensor.lidar"], cfg["lidar_x"], cfg["lidar_y"], cfg["lidar_yaw"]
    )
    assert math.dist((x1, y1), (x2, y2)) == pytest.approx(67.11)


def test_lidar_is_the_highest_part(built):
    parts = frame_gates.by_label(built[0])
    top = parts["ref_lidar"].bounding_box().max.Z
    assert all(p.bounding_box().max.Z < top for lbl, p in parts.items() if lbl != "ref_lidar")


# ---- bad cases --------------------------------------------------------------------------------------------------


def test_part_1_mm_into_the_band_fails(built):
    z = band_z(built)
    asm = variant(built, extra={"ref_mast": Pos(-60, -60, z - 9) * Box(5, 5, 20)})
    assert any("optical band" in f.message for f in fov(built, asm))


def test_part_higher_than_the_lidar_fails(built):
    asm = variant(built, extra={"ref_mast": Pos(-60, -60, 120) * Box(5, 5, 100)})
    assert any("not below the lidar top" in f.message for f in fov(built, asm))


def test_raised_lidar_seat_fails(built):
    _, cfg, _, comp = built
    z = comp["chassis"].shelf_top_z + cfg["deck_t"] + 5
    raised = payload.lidar_ref(comp["sensor.lidar"], cfg["lidar_x"], cfg["lidar_y"], cfg["lidar_yaw"], z)
    asm = variant(built, replace={"ref_lidar": raised})
    assert any("seat z" in f.message for f in fov(built, asm))
    assert any(f.where == "ref_lidar" for f in frame_gates.continuity(asm, cfg))


def test_66_mm_lidar_holes_fail(built):
    comp = built[3]
    wrong = dataclasses.replace(comp["sensor.lidar"], ear_spacing=66.0)
    deck_66 = frame_gates.by_label(variant(built, comp_change={"sensor.lidar": wrong}))["deck"]
    asm = variant(built, replace={"deck": deck_66})
    assert any("slamtec_mapper" in f.where and "no deck hole" in f.message for f in mount(built, asm))


def test_board_hole_missing_fails(built):
    _, cfg, facts, comp = built
    moved = {**cfg, "pi_x": cfg["pi_x"] + 1.0}
    deck_moved = frame_gates.by_label(model.assemble_all(comp, moved, facts))["deck"]
    asm = variant(built, replace={"deck": deck_moved})
    assert any("pi5" in f.where for f in mount(built, asm))


def test_screw_that_reaches_the_deck_bottom_fails(built):
    _, cfg, _, comp = built
    long_only = dataclasses.replace(comp["screw.lidar"], lengths=(12.0,))
    assert payload.lidar_screw_length(long_only, comp["sensor.lidar"], cfg) is None
    asm = built[0]
    errs = frame_gates.mounts(
        asm, cfg, {**comp, "screw.lidar": long_only}, built[2]["print.toml"], built[2]["hardware.toml"]
    )
    assert any("store length" in f.message for f in errs)


def test_lidar_ports_away_from_the_center_fail(built):
    _, cfg, _, comp = built
    turned = {**cfg, "lidar_yaw": 90.0}
    msgs = [f.message for f in frame_gates.fov(built[0], comp["sensor.lidar"], comp["chassis"], turned)]
    assert any("ports point away from the car center" in m for m in msgs)


def test_pi_holes_match_the_pi_facts(built):
    """The Pi deck holes, from the deck geometry, against the [pi5] facts: 58 x 49 mm rectangle, pilot diameter."""
    asm, cfg, facts, _ = built
    hw = facts["hardware.toml"]
    p, d = hw["pi5"], hw["fasteners"]["m25_pilot"]
    deck = frame_gates.by_label(asm)["deck"]
    pi = [h for h in checks.holes(deck) if abs(h.diameter - d) < 1e-6]
    assert len(pi) == 4
    xs = sorted({round(h.x, 3) for h in pi})
    ys = sorted({round(h.y, 3) for h in pi})
    # turned 90 degrees: the 58 mm (hole_dx) side is along X, the 49 mm (hole_dy) side along Y. The hole pattern is
    # 42.5 - 3.5 - 29 = 10 mm from the board center, away from the port end; the ports face -X, so the pattern is at +X
    assert cfg["pi_rot"] == 90.0
    assert (xs[1] - xs[0], ys[1] - ys[0]) == pytest.approx((p["hole_dx"], p["hole_dy"]))
    offset = p["length"] / 2 - p["hole_inset"] - p["hole_dx"] / 2
    assert (sum(xs) / 2, sum(ys) / 2) == pytest.approx((cfg["pi_x"] + offset, cfg["pi_y"]))


def test_low_board_standoff_fails(built):
    """The rev3 board needs at least standoff_min under its bare copper side."""
    _, cfg, facts, comp = built
    low = {**cfg, "pcb_standoff_h": 4.0}
    deck = frame_gates.by_label(model.assemble_all(comp, low, facts))["deck"]
    asm = variant(built, replace={"deck": deck})
    assert any("pcb_rev3" in f.where and "standoff" in f.message for f in mount(built, asm))
