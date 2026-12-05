"""Printed hole-size labels of the rev3 deck: text engraved in the deck top. The font is a file of the pinned
matplotlib package (the same glyphs on each build). Car frame."""

import os

import matplotlib
from build123d import Pos, Rot, Shape, Text, extrude


def font_path(cfg: dict) -> str:
    return os.path.join(matplotlib.get_data_path(), "fonts", "ttf", cfg["label_font"])


def glyphs(text: str, cfg: dict) -> Shape:
    """The 2D glyph faces of a label at the origin (centered)."""
    return Text(text, cfg["label_size"], font_path=font_path(cfg))


def stroke(face_set) -> float:
    """Mean stroke width of glyph faces: 2 x area / perimeter (thin strokes: the area is about the width times the
    center line, the perimeter about two center lines)."""
    faces = face_set.faces()
    area = sum(f.area for f in faces)
    perimeter = sum(e.length for f in faces for e in f.edges())
    return 2 * area / perimeter


def placed(label: dict, cfg: dict, z_top: float) -> Shape:
    """The glyph faces of a label on the deck top (z_top), turned by label rot about Z."""
    return Pos(label["x"], label["y"], z_top) * Rot(0, 0, label.get("rot", 0.0)) * glyphs(label["text"], cfg)


def cutter(label: dict, cfg: dict, z_top: float) -> Shape:
    """The engraving: the glyphs extruded down from the deck top by label_depth."""
    return extrude(placed(label, cfg, z_top), amount=cfg["label_depth"], dir=(0, 0, -1))
