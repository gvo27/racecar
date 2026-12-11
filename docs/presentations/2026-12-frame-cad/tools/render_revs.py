"""Shaded renders for the frame CAD deck: frame rev1 and rev2 (on their stand-in chassis and alone), and the
frame rev3 section and underside. Uses the scene and camera code of the progress deck (render_cad.py).

Run in the deck image (rccar-deck:local).
Usage: python render_revs.py <parts_rev1> <parts_rev2> <parts_rev3> <section_parts> <out_dir>
Each parts folder holds the STL files and manifest.json of export_parts.py (section: drawings.py).
"""

import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parents[2] / "2026-12-progress" / "tools")
)
import pyvista as pv
from render_cad import load, scene, shoot

ISO = [(1.0, -1.25, 0.85), (0, 0, 0), (0, 0, 1)]
BELOW = [(0.9, -1.1, -0.55), (0, 0, 0), (0, 0, 1)]
SECTION = [(0.3, -1.0, 0.45), (0, 0, 0), (0, 0, 1)]
CHASSIS = ("ref_wheel", "ref_battery", "ref_motor", "ref_chassis_zone", "ref_body_post")
PAYLOAD = (
    "ref_pi5",
    "ref_lidar",
    "ref_mapper",
    "ref_pcb",
    "ref_rangefinder",
    "ref_screw",
)


def main(rev1: str, rev2: str, rev3: str, section: str, out_dir: str) -> int:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for tag, folder in (("rev1", rev1), ("rev2", rev2)):
        parts = load(Path(folder))
        shoot(scene(parts), out / f"{tag}_system_iso.png", ISO, 1.25)
        shoot(
            scene(parts, hide=CHASSIS + PAYLOAD), out / f"{tag}_frame_iso.png", ISO, 1.3
        )
    parts = load(Path(rev3))
    pl = scene(parts, hide=CHASSIS + PAYLOAD)
    pl.add_light(
        pv.Light(
            position=(0.5, -1, -1.5),
            focal_point=(0, 0, 0),
            intensity=0.8,
            light_type="scene light",
        )
    )
    shoot(pl, out / "rev3_frame_below.png", BELOW, 1.3)
    cut = load(Path(section))
    shoot(scene(cut), out / "rev3_section.png", SECTION, 1.35)
    # close-up of the front stud: deck, anchor shelf, stud and wing nut in the cut plane
    pl = scene(cut)
    pl.camera_position = [(113 + 45, 28 - 170, 58 + 70), (113, 28, 56), (0, 0, 1)]
    pl.screenshot(str(out / "rev3_section_stud.png"), transparent_background=True)
    pl.close()
    print("wrote", out / "rev3_section_stud.png")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:6]))
