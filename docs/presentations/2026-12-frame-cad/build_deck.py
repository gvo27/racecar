"""Build frame_cad.pptx from the owner skeleton (skeleton.pptx): fill the rev1 and rev2 slides, add the
comparison, drawing and section slides, and write the speaker notes.

The skeleton stays unchanged. Its slides keep their content; only slides 3 and 4 get pictures and new notes.
Run in the deck image (rccar-deck:local) from the repo root: python docs/presentations/2026-12-frame-cad/build_deck.py
"""

import copy
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.util import Inches

HERE = Path(__file__).resolve().parent
IMG = HERE / "img"
I = Inches

# content area of the CONTENT layout (inches): under the title, above the footer
X0, Y0, X1, Y1 = 0.6, 1.45, 12.73, 6.75


def picture(slide, name: str, x, y, w, h, align="center"):
    """Add img/<name>.png, as large as fits in the box (x, y, w, h), centered (or aligned left/top)."""
    path = IMG / f"{name}.png"
    iw, ih = Image.open(path).size
    s = min(w / iw, h / ih)
    pw, ph = iw * s, ih * s
    px = x if align == "left" else x + (w - pw) / 2
    py = y if align == "top" else y + (h - ph) / 2
    pic = slide.shapes.add_picture(str(path), I(px), I(py), I(pw), I(ph))
    pic.name = name
    return pic


NOTES_BODY = None  # body placeholder of an existing notes page (the notes master of the skeleton has none)


def notes(slide, lines):
    ns = slide.notes_slide
    if ns.notes_text_frame is None:
        ns.shapes._spTree.append(copy.deepcopy(NOTES_BODY))
    ns.notes_text_frame.text = "\n".join(f"- {t}" for t in lines)


def new_slide(prs, like, title: str, badge: str):
    """A new slide with the layout of `like`, its badge and slide number (copied), and a title."""
    s = prs.slides.add_slide(like.slide_layout)
    for ph in list(
        s.placeholders
    ):  # the title comes from `like`, with its position and format
        ph._element.getparent().remove(ph._element)
    for sh in like.shapes:
        if (
            sh.is_placeholder
            or sh.name == "Section badge"
            or (sh.has_text_frame and "slidenum" in sh._element.xml)
        ):
            s.shapes._spTree.append(copy.deepcopy(sh._element))
    for sh in s.shapes:
        if sh.is_placeholder:
            sh.text_frame.paragraphs[0].runs[0].text = title
        elif sh.name == "Section badge":
            sh.text_frame.paragraphs[0].runs[0].text = badge
    return s


def move(prs, slide, index: int):
    """Put `slide` at position `index` (0-based) in the slide order."""
    lst = prs.slides._sldIdLst
    for el in lst:
        if prs.slides.part.related_part(el.rId) is slide.part:
            lst.remove(el)
            lst.insert(index, el)
            return


def main() -> None:
    prs = Presentation(str(HERE / "skeleton.pptx"))
    sl = list(prs.slides)
    global NOTES_BODY
    NOTES_BODY = sl[4].notes_slide.notes_placeholder._element
    rev1, rev2, rev3, closeup, details = sl[2], sl[3], sl[4], sl[5], sl[6]

    # rev1 and rev2: frame alone (left), drawing (right), the frame on the stand-in chassis (small, bottom left)
    for s, tag in ((rev1, "rev1"), (rev2, "rev2")):
        picture(s, f"{tag}_frame_iso", X0, Y0 + 0.1, 4.6, 3.1)
        picture(s, f"{tag}_system_iso", X0 + 0.6, Y0 + 3.3, 3.4, 2.0)
        picture(s, f"frame_{tag}_drawing", X0 + 4.9, Y0, X1 - X0 - 4.9, Y1 - Y0)
    notes(
        rev1,
        [
            "Rev1: two deck halves (front and rear) joined by a splice plate, held on the four body posts.",
            "Drawing: third-angle projection, top view above the front view; overall 280 x 132 mm.",
            "Status: unusable. The mounting position conflicts with chassis parts, and the model has no motor barrel.",
            "Lesson: model the chassis parts that the frame touches before you design the frame.",
        ],
    )
    notes(
        rev2,
        [
            "Rev2: one-piece deck (232 x 132 mm) and a snap anchor on the motor plate (blue).",
            "Status: unusable. The snap pin does not reach through the deck, the deck hits chassis parts at the front,",
            "  and the motor plate is a thin plastic part, not a stable mount (print findings P-002 to P-004).",
            "Lesson: a check on an assumed value is not a fit. Measure the real part first.",
        ],
    )

    # comparison: the three top views at one scale
    cmp_ = new_slide(prs, rev3, "Revisions", "03")
    picture(cmp_, "compare_top", X0, Y0 + 0.2, X1 - X0, Y1 - Y0 - 0.2)
    notes(
        cmp_,
        [
            "Same scale, same car centerline: rev1 280 x 132, rev2 232 x 132, rev3 289.7 x 180 mm (with anchors and latch).",
            "Rev3 is wider in the middle, between the wheels: room for the Pi 5, the LiDAR and the power board.",
            "Rev3 is the only revision that sits on measured parts: the anchors come from the owner's fitted part.",
        ],
    )

    # rev3 drawing sheets
    drw = new_slide(prs, rev3, "Drawing", "03")
    picture(drw, "frame_rev3_drawing", X0, Y0, X1 - X0, Y1 - Y0)
    notes(
        drw,
        [
            "Rev3 frame: deck, two anchors and the rangefinder latch. Third-angle projection, mm.",
            "Stud pattern 226 x 56 mm: four M4 studs with wing nuts. No tools for the battery swap.",
            "The section line A-A goes through the left studs (next slides).",
            "The views come from the code model (build123d) with hidden-line removal, not from SolidWorks.",
        ],
    )
    deck = new_slide(prs, rev3, "Deck", "03")
    picture(deck, "rev3_deck_drawing", X0, Y0, X1 - X0, Y1 - Y0)
    notes(
        deck,
        [
            "One-piece deck, 6.5 mm plate: 248 mm long, 180 mm wide in the middle, 80 mm at the ends (over the tyres).",
            "Round stud holes at the front, slots along X at the rear: they take +-1 mm of the stud span.",
            "Hole diameter in the model = nominal + 0.2 mm, because FDM prints holes small (M4 CLR 4.5 -> 4.7).",
            "Engraved labels give the hole size for assembly: CLR clearance, INS heat-set insert, PIL pilot.",
        ],
    )
    anc = new_slide(prs, rev3, "Anchors", "03")
    picture(anc, "rev3_anchors_drawing", X0, Y0, 8.4, Y1 - Y0)
    picture(anc, "rev3_frame_below", X0 + 8.6, Y0, X1 - X0 - 8.6, Y1 - Y0)
    notes(
        anc,
        [
            "Rear anchor (left) and front anchor (right): they bolt to the TT-02 body-post mounts.",
            "Source: the owner's printed and fitted anchor, measured and remodeled; a test compares the model with that mesh.",
            "The front anchor goes on forward as the rangefinder shelf; the latch (green) holds the sensor.",
            "Render from below: the anchors are the only parts that touch the chassis.",
        ],
    )
    sec = new_slide(prs, rev3, "Section A-A", "03")
    picture(sec, "rev3_section_drawing", X0, Y0, X1 - X0, Y1 - Y0)
    notes(
        sec,
        [
            "Section through the left stud axes. Hatched: printed parts. Studs and wing nuts are not cut (drawing practice).",
            "Detail B: the nut sits in a pocket under the deck; the stud goes through the anchor shelf and the deck.",
            "Stack from the bottom: anchor shelf, deck, washer, wing nut.",
        ],
    )
    sec3d = new_slide(prs, rev3, "Section View", "03")
    half = (X1 - X0 - 0.3) / 2
    picture(sec3d, "rev3_section", X0, Y0, half, Y1 - Y0)
    picture(sec3d, "rev3_section_stud", X0 + half + 0.3, Y0, half, Y1 - Y0)
    notes(
        sec3d,
        [
            "Same cut as a 3D section view (red = cut face), like a SolidWorks section view.",
            "Right: the front stud. Wing nut on top, deck, anchor shelf, nut in its pocket.",
        ],
    )

    # order: title, hardware, rev1, rev2, revisions, rev3, closeup, drawing, deck, anchors, section x2, details, ...
    for i, s in enumerate((cmp_, rev3, closeup, drw, deck, anc, sec, sec3d, details)):
        move(prs, s, 4 + i)
    prs.save(str(HERE / "frame_cad.pptx"))
    print("wrote", HERE / "frame_cad.pptx", len(prs.slides), "slides")


if __name__ == "__main__":
    main()
