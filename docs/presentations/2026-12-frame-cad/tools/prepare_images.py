"""Trim the renders and drawings and copy them to img/ for the frame CAD deck.

Run in the deck image (rccar-deck:local) from the repo root. Input: build/framedeck/renders (transparent PNG)
and build/framedeck/draw (transparent PNG). Output: docs/presentations/2026-12-frame-cad/img/, at most MAX_W px wide.
"""

from pathlib import Path

from PIL import Image

SRC = Path("build/framedeck")
DST = Path("docs/presentations/2026-12-frame-cad/img")
MAX_W = 2400
PAD = 16

RENDERS = [
    "rev1_system_iso",
    "rev1_frame_iso",
    "rev2_system_iso",
    "rev2_frame_iso",
    "rev3_frame_below",
    "rev3_section",
    "rev3_section_stud",
]
DRAWINGS = [
    "frame_rev1_drawing",
    "frame_rev2_drawing",
    "frame_rev3_drawing",
    "rev3_deck_drawing",
    "rev3_anchors_drawing",
    "rev3_section_drawing",
    "compare_top",
]


def fit(im: Image.Image) -> Image.Image:
    if im.width > MAX_W:
        im = im.resize((MAX_W, round(im.height * MAX_W / im.width)), Image.LANCZOS)
    return im


def main() -> None:
    DST.mkdir(parents=True, exist_ok=True)
    for sub, n in [("renders", n) for n in RENDERS] + [("draw", n) for n in DRAWINGS]:
        im = Image.open(SRC / sub / f"{n}.png").convert("RGBA")
        l, t, r, b = im.getchannel("A").getbbox()
        im = im.crop(
            (
                max(l - PAD, 0),
                max(t - PAD, 0),
                min(r + PAD, im.width),
                min(b + PAD, im.height),
            )
        )
        fit(im).save(DST / f"{n}.png", optimize=True)
        print("wrote", DST / f"{n}.png")


if __name__ == "__main__":
    main()
