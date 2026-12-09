"""Prepare the deck images: crop renders to content, rasterize SVG logos and the schematic, crop photos.

Run in the deck image (rccar-deck:local) from the repo root:
  python docs/presentations/2026-12-progress/tools/prepare_images.py
Inputs: build/deck/{renders,kicad,cam} (made by the other tools) and img/web (downloaded).
Output: docs/presentations/2026-12-progress/img/ (committed).
"""

import shutil
from pathlib import Path

import cairosvg
from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "img"
WEB = IMG / "web"
BUILD = ROOT.parents[2] / "build" / "deck"


def trim(src: Path, dst: Path, pad: int = 24, bg=None) -> None:
    """Crop to the non-background content (alpha, or a solid bg color), keep a small pad."""
    im = Image.open(src).convert("RGBA")
    if bg is None:
        box = im.getchannel("A").point(lambda a: 255 if a > 8 else 0).getbbox()
    else:
        diff = ImageChops.difference(
            im.convert("RGB"), Image.new("RGB", im.size, bg)
        ).convert("L")
        box = diff.point(lambda v: 255 if v > 18 else 0).getbbox()
    if box:
        l, t, r, b = box
        im = im.crop(
            (
                max(l - pad, 0),
                max(t - pad, 0),
                min(r + pad, im.width),
                min(b + pad, im.height),
            )
        )
    im.save(dst)
    print("trim", dst.name, im.size)


def svg(src: Path, dst: Path, width: int = 1200) -> None:
    cairosvg.svg2png(url=str(src), write_to=str(dst), output_width=width)
    trim(dst, dst, pad=4)


def main() -> None:
    IMG.mkdir(exist_ok=True)
    # frame renders (pyvista, transparent)
    for n in (
        "system_iso",
        "system_rear",
        "system_top",
        "frame_iso",
        "frame_exploded",
        "rangefinder_seat",
    ):
        trim(BUILD / "renders" / f"{n}.png", IMG / f"cad_{n}.png")
    # KiCad renders
    trim(BUILD / "kicad" / "rev3_iso_parts_t.png", IMG / "pcb_rev3_iso.png")
    trim(BUILD / "kicad" / "rev1_iso_parts_t.png", IMG / "pcb_rev1_iso.png")
    trim(BUILD / "kicad" / "rev3_top_parts_t.png", IMG / "pcb_rev3_top.png")
    trim(BUILD / "kicad" / "rev3_bottom.png", IMG / "pcb_rev3_bottom.png")
    shutil.copy(BUILD / "kicad" / "rev3_iso_parts.png", IMG / "pcb_rev3_hero.png")
    # schematic: white page, crop to the drawing
    sch = BUILD / "kicad" / "sch3" / "rc_power_board.svg"
    cairosvg.svg2png(
        url=str(sch),
        write_to=str(IMG / "pcb_schematic.png"),
        output_width=3200,
        background_color="white",
    )
    trim(
        IMG / "pcb_schematic.png", IMG / "pcb_schematic.png", pad=20, bg=(255, 255, 255)
    )
    full = Image.open(IMG / "pcb_schematic.png")
    # zoom: the top row of the sheet (battery input, ESC/servo, compute 5 V), without the notes column
    full.crop((0, 0, int(full.width * 0.77), int(full.height * 0.465))).save(
        IMG / "pcb_schematic_zoom.png"
    )
    # toolpaths (matplotlib, transparent)
    trim(BUILD / "cam" / "tp_Setup3.png", IMG / "cam_toolpath_bcu.png")
    trim(BUILD / "cam" / "tp_Setup5.png", IMG / "cam_toolpath_fcu.png")
    # logos
    for n in ("kicad_logo", "docker_logo", "ros_logo", "autoware_logo"):
        svg(WEB / f"{n}.svg", IMG / f"{n}.png")
    # Slamtec Mapper: crop the device out of the banner image
    m = Image.open(WEB / "mapper_section1.webp").convert("RGB")
    w, h = m.size
    m.crop((int(w * 0.40), int(h * 0.36), int(w * 0.62), int(h * 0.95))).save(
        IMG / "web_mapper.jpg", quality=92
    )
    print("crop web_mapper.jpg")


if __name__ == "__main__":
    main()
