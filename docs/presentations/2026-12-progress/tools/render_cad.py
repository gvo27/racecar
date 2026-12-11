"""Render clean, shaded views of the frame_rev3 full system for the deck (pyvista, offscreen).

Input: the STL parts and manifest.json from export_parts.py, and optionally the KiCad board GLB.
Run in the deck image (rccar-deck:local). Usage: python render_cad.py <parts_dir> <board.glb|-> <out_dir>
Visual only: the staged chassis parts (ref_*) are envelopes, not real geometry.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pyvista as pv

W, H = 2400, 1600

# part label (last path item, prefix match) -> (color, opacity); printed parts strong, refs quiet
STYLE = [
    ("deck", ("#e8892b", 1.0)),
    ("anchor", ("#2f6fd6", 1.0)),
    ("latch", ("#3fa45b", 1.0)),
    ("splice", ("#2f6fd6", 1.0)),
    ("section_face", ("#d64545", 1.0)),
    ("ref_mapper", ("#3a3a3f", 0.55)),
    ("ref_body_post", ("#9a9aa0", 0.6)),
    ("ref_pcb_rev3", ("#1f6b35", 1.0)),
    ("ref_pi5", ("#2e8b57", 0.85)),
    ("ref_lidar", ("#3a3a3f", 0.55)),
    ("ref_rangefinder", ("#202024", 1.0)),
    ("ref_battery_holder", ("#9a9aa0", 0.35)),
    ("ref_battery", ("#1d3f8f", 0.8)),
    ("ref_wheel", ("#1b1b1d", 1.0)),
    ("ref_motor", ("#b0b0b8", 0.9)),
    ("ref_chassis_zone", ("#9a9aa0", 0.18)),
    ("ref_", ("#b9bcc4", 1.0)),  # studs, wings, screws, bolts
]


def style(label: str):
    leaf = label.rsplit("/", 1)[-1]
    for key, s in STYLE:
        if leaf.startswith(key):
            return s
    return ("#999999", 1.0)


def load(parts_dir: Path):
    out = []
    for p in json.loads((parts_dir / "manifest.json").read_text()):
        mesh = pv.read(parts_dir / p["file"])
        out.append((p["label"].rsplit("/", 1)[-1], mesh))
    return out


def board_mesh(glb: str, target: pv.PolyData):
    """Load the KiCad GLB and fit it onto the ref_pcb_rev3 envelope (same footprint, board top up)."""
    scene = pv.read(glb)
    blocks = scene if isinstance(scene, pv.MultiBlock) else pv.MultiBlock([scene])
    meshes = []

    def walk(b):
        for item in b:
            if isinstance(item, pv.MultiBlock):
                walk(item)
            elif item is not None and item.n_points:
                meshes.append(item.extract_surface(algorithm="dataset_surface"))

    walk(blocks)
    merged = pv.merge(meshes)
    merged.points *= 1000.0 if merged.length < 5 else 1.0  # GLB in metres
    # glTF is Y-up: turn to Z-up
    merged.rotate_x(90, inplace=True)
    b, t = np.array(merged.bounds), np.array(target.bounds)
    if (b[1] - b[0] > b[3] - b[2]) != (t[1] - t[0] > t[3] - t[2]):
        merged.rotate_z(90, inplace=True)
        b = np.array(merged.bounds)
    shift = [
        (t[0] + t[1] - b[0] - b[1]) / 2,
        (t[2] + t[3] - b[2] - b[3]) / 2,
        t[4] - b[4],
    ]
    merged.translate(shift, inplace=True)
    return meshes, merged


def scene(parts, explode=0.0, hide=(), board=None):
    pl = pv.Plotter(off_screen=True, window_size=(W, H), lighting="none")
    pl.set_background("white")
    pl.add_light(
        pv.Light(
            position=(1, -1, 2),
            focal_point=(0, 0, 0),
            intensity=0.9,
            light_type="scene light",
        )
    )
    pl.add_light(
        pv.Light(
            position=(-1, 1, 1),
            focal_point=(0, 0, 0),
            intensity=0.35,
            light_type="scene light",
        )
    )
    pl.add_light(pv.Light(light_type="headlight", intensity=0.35))
    for name, mesh in parts:
        if any(name.startswith(h) for h in hide):
            continue
        if board is not None and name.startswith("ref_pcb_rev3"):
            continue
        m = mesh.copy()
        if explode:
            lift = {
                "deck": 1.0,
                "latch": 1.6,
                "ref_rangefinder": 1.6,
                "ref_pi5": 1.8,
                "ref_lidar": 2.4,
                "ref_pcb_rev3": 1.8,
                "ref_stud": 1.2,
                "ref_wing": 2.0,
                "ref_screw": 2.6,
                "ref_latch_bolt": 2.2,
            }
            for k, f in lift.items():
                if name.startswith(k):
                    m.translate((0, 0, explode * f), inplace=True)
        color, op = style(name)
        pl.add_mesh(
            m,
            color=color,
            opacity=op,
            smooth_shading=True,
            specular=0.25,
            specular_power=20,
            split_sharp_edges=True,
        )
    if board is not None:
        bm = board.copy()
        if explode:
            bm.translate((0, 0, explode * 1.8), inplace=True)
        pl.add_mesh(
            bm, scalars=None, color="#1f6b35", smooth_shading=True, specular=0.3
        )
    pl.enable_anti_aliasing("ssaa")
    return pl


def shoot(pl, out: Path, view, zoom=1.0):
    pl.camera_position = view
    pl.reset_camera()
    pl.camera.zoom(zoom)
    pl.screenshot(str(out), transparent_background=True)
    pl.close()
    print("wrote", out)


def main(parts_dir: str, glb: str, out_dir: str) -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    parts = load(Path(parts_dir))
    board = None
    if glb != "-":
        target = next(m for n, m in parts if n.startswith("ref_pcb_rev3"))
        _, board = board_mesh(glb, target)
    iso = [(1.0, -1.25, 0.85), (0, 0, 0), (0, 0, 1)]
    iso_rear = [(-1.0, -1.1, 0.8), (0, 0, 0), (0, 0, 1)]
    top = [(0, 0, 1), (0, 0, 0), (1, 0, 0)]
    shoot(scene(parts, board=board), out / "system_iso.png", iso, 1.25)
    shoot(scene(parts, board=board), out / "system_rear.png", iso_rear, 1.25)
    shoot(scene(parts, board=board), out / "system_top.png", top, 1.2)
    frame_only = (
        "ref_wheel",
        "ref_battery",
        "ref_motor",
        "ref_chassis_zone",
        "ref_pi5",
        "ref_lidar",
        "ref_pcb",
    )
    shoot(scene(parts, hide=frame_only), out / "frame_iso.png", iso, 1.3)
    shoot(
        scene(parts, explode=30.0, hide=frame_only),
        out / "frame_exploded.png",
        iso,
        1.2,
    )
    # rangefinder seat close-up: front anchor, latch, rangefinder
    seat = [
        p
        for p in parts
        if p[0].startswith(
            ("anchor_front", "latch", "ref_rangefinder", "ref_latch_bolt")
        )
    ]
    shoot(
        scene(seat),
        out / "rangefinder_seat.png",
        [(1.0, -0.9, 0.7), (0, 0, 0), (0, 0, 1)],
        1.3,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
