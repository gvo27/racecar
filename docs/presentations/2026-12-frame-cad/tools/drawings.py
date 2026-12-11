"""Drawing-style orthographic views with dimensions, for the frame CAD deck.

The printed parts are projected with hidden-line removal (build123d project_to_viewport) and drawn with
matplotlib. Third-angle layout: the top view above the front view (car seen from its right side, -Y), the right
view (car seen from the front, +X) at the right of the front view. Units: mm.

Picture only: the dimensions are measured on the model (bounding boxes, projected circles) or read from the
design parameters. They are not a released drawing.

Usage (CAD image, PYTHONPATH = mechanical/src of the commit that has the model):
  python drawings.py <model> <out_dir>    frame_rev1 | frame_rev2 | frame_rev3
  python drawings.py compare <out_dir>    the three frames from the JSON files of the runs above (no build123d)
frame_rev3 also writes the deck, anchor and section sheets and the cut parts (STL + manifest.json) for render_cad.py.
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Circle, PathPatch
from matplotlib.path import Path as MPath

FAR = 2000.0
# view -> (viewport origin, up). 2D axes of the result: top (X, Y), front (X, Z), right (Y, Z)
VIEWS = {
    "top": ((0, 0, FAR), (0, 1, 0)),
    "front": ((0, -FAR, 0), (0, 0, 1)),
    "right": ((FAR, 0, 0), (0, 0, 1)),
}
INK, HID, DIM, CEN = "#111111", "#9aa0a8", "#1f4e9c", "#6b7480"
GAP = 45.0  # mm between views (room for dimensions)
FS = 11  # dimension text (pt)
MM_PER_IN = 52.0  # sheet mm per figure inch (sets the text size against the parts)


def fmt(v: float) -> str:
    return f"{v:.1f}".rstrip("0").rstrip(".")


# ---------------------------------------------------------------- projection (build123d)


def leaves(shape):
    kids = getattr(shape, "children", None)
    if kids:
        return [leaf for k in kids for leaf in leaves(k)]
    return [shape]


def name(part) -> str:
    return getattr(part, "label", "") or ""


def edge_pts(e):
    from build123d import GeomType

    n = 2 if e.geom_type == GeomType.LINE else max(8, int(e.length / 0.6) + 1)
    return [[p.X, p.Y] for p in (e.position_at(t) for t in np.linspace(0, 1, n))]


def project(parts, view: str, hidden=True) -> dict:
    from build123d import Compound, GeomType

    org, up = VIEWS[view]
    vis, hid = Compound(list(parts)).project_to_viewport(org, up, (0, 0, 0))
    circles = [
        [e.arc_center.X, e.arc_center.Y, e.radius, bool(e.is_closed)]
        for e in vis
        if e.geom_type == GeomType.CIRCLE
    ]
    return {
        "vis": [edge_pts(e) for e in vis],
        "hid": [edge_pts(e) for e in hid] if hidden else [],
        "circles": circles,
        "fills": [],
    }


def wire_pts(w):
    n = max(24, int(w.length / 0.5))
    return [[p.X, p.Z] for p in (w.position_at(t) for t in np.linspace(0, 1, n))]


# ---------------------------------------------------------------- sheet (matplotlib only)


class View:
    def __init__(self, data: dict, scale=1.0):
        self.d, self.s = data, scale
        pts = np.concatenate([np.array(p) for p in data["vis"]])
        self.lo, self.hi = pts.min(0), pts.max(0)
        self.off = np.zeros(2)
        self.clip = None  # (center, radius) in view coordinates, for a detail view

    def place(self, x=None, y=None):
        """Put the view so that its box starts at sheet x and/or y."""
        if x is not None:
            self.off[0] = x - self.lo[0] * self.s
        if y is not None:
            self.off[1] = y - self.lo[1] * self.s
        return self

    def P(self, x, y):
        return np.array([x, y]) * self.s + self.off

    @property
    def box(self):
        if self.clip is not None:
            c, r = self.clip
            return self.P(c[0] - r, c[1] - r), self.P(c[0] + r, c[1] + r)
        return self.P(*self.lo), self.P(*self.hi)


class Sheet:
    def __init__(self):
        self.views: list[View] = []
        self.dims = []  # callables(ax)

    def add(self, v: View) -> View:
        self.views.append(v)
        return v

    # dimensions in view coordinates
    def hdim(self, v, x0, x1, y_obj0, y_obj1, at, text=None):
        self.dims.append(
            ("h", v, x0, x1, y_obj0, y_obj1, at, text or fmt(abs(x1 - x0)))
        )

    def vdim(self, v, y0, y1, x_obj0, x_obj1, at, text=None):
        self.dims.append(
            ("v", v, y0, y1, x_obj0, x_obj1, at, text or fmt(abs(y1 - y0)))
        )

    def leader(self, v, x, y, dx, dy, text):
        self.dims.append(("l", v, x, y, dx, dy, text))

    def label(self, v, x, y, text, size=FS + 3, weight="bold"):
        self.dims.append(("t", v, x, y, text, size, weight))

    def cut_line(self, v, x0, x1, y, letter):
        self.dims.append(("c", v, x0, x1, y, letter))

    def detail_ring(self, v, x, y, r, letter):
        self.dims.append(("r", v, x, y, r, letter))

    def _draw_dim(self, ax, d):
        kind, v = d[0], d[1]
        arrow = {
            "arrowstyle": "<|-|>",
            "color": DIM,
            "lw": 0.7,
            "shrinkA": 0,
            "shrinkB": 0,
            "mutation_scale": 9,
        }
        if kind in ("h", "v"):
            _, _, a0, a1, o0, o1, at, text = d
            ext = []
            if kind == "h":
                p0, p1 = v.P(a0, o0), v.P(a1, o1)
                line_at = v.P(0, at)[1]
                for p in (p0, p1):
                    s = np.sign(line_at - p[1]) or 1
                    ext.append(((p[0], p[0]), (p[1] + 2 * s, line_at + 2.5 * s)))
                ax.annotate("", (p0[0], line_at), (p1[0], line_at), arrowprops=arrow)
                ax.text(
                    (p0[0] + p1[0]) / 2,
                    line_at + 1.2,
                    text,
                    ha="center",
                    va="bottom",
                    fontsize=FS,
                    color=DIM,
                )
            else:
                p0, p1 = v.P(o0, a0), v.P(o1, a1)
                line_at = v.P(at, 0)[0]
                for p in (p0, p1):
                    s = np.sign(line_at - p[0]) or 1
                    ext.append(((p[0] + 2 * s, line_at + 2.5 * s), (p[1], p[1])))
                ax.annotate("", (line_at, p0[1]), (line_at, p1[1]), arrowprops=arrow)
                ax.text(
                    line_at - 1.2,
                    (p0[1] + p1[1]) / 2,
                    text,
                    ha="right",
                    va="center",
                    fontsize=FS,
                    color=DIM,
                    rotation=90,
                )
            for xs, ys in ext:
                ax.plot(xs, ys, color=DIM, lw=0.5)
        elif kind == "l":
            _, _, x, y, dx, dy, text = d
            p = v.P(x, y)
            ax.annotate(
                text,
                p,
                p + np.array([dx, dy]),
                fontsize=FS,
                color=DIM,
                ha="left" if dx >= 0 else "right",
                va="center",
                arrowprops={
                    "arrowstyle": "-|>",
                    "color": DIM,
                    "lw": 0.7,
                    "shrinkA": 2,
                    "shrinkB": 0,
                    "mutation_scale": 9,
                },
            )
        elif kind == "t":
            _, _, x, y, text, size, weight = d
            p = v.P(x, y)
            ax.text(
                *p, text, fontsize=size, color=INK, ha="center", va="top", weight=weight
            )
        elif kind == "c":
            _, _, x0, x1, y, letter = d
            a, b = v.P(x0, y), v.P(x1, y)
            ax.plot([a[0], b[0]], [a[1], b[1]], color=INK, lw=0.6, dashes=(12, 3, 2, 3))
            for p in (a, b):
                ax.plot([p[0] - 4, p[0] + 4], [p[1], p[1]], color=INK, lw=1.8)
                ax.annotate(
                    "",
                    (p[0], p[1] + 12),
                    (p[0], p[1]),
                    arrowprops={
                        "arrowstyle": "-|>",
                        "color": INK,
                        "lw": 1.2,
                        "mutation_scale": 12,
                    },
                )
                ax.text(
                    p[0],
                    p[1] + 14,
                    letter,
                    ha="center",
                    va="bottom",
                    fontsize=FS + 3,
                    weight="bold",
                    color=INK,
                )
        elif kind == "r":
            _, _, x, y, r, letter = d
            c = v.P(x, y)
            ax.add_patch(Circle(c, r * v.s, fill=False, ec=INK, lw=0.7, ls=(0, (6, 3))))
            ax.text(
                c[0] + r * v.s * 0.75,
                c[1] + r * v.s * 0.75,
                letter,
                fontsize=FS + 3,
                weight="bold",
                color=INK,
            )

    def _draw_view(self, ax, v: View):
        clip = None
        if v.clip is not None:
            c, r = v.clip
            clip = Circle(v.P(*c), r * v.s, transform=ax.transData)
            ax.add_patch(Circle(v.P(*c), r * v.s, fill=False, ec=INK, lw=0.8))
        for outer_and_holes, hatch in v.d["fills"]:
            verts, codes = [], []
            for ring in outer_and_holes:
                ring = np.array(ring) * v.s + v.off
                verts += list(ring) + [ring[0]]
                codes += (
                    [MPath.MOVETO]
                    + [MPath.LINETO] * (len(ring) - 1)
                    + [MPath.CLOSEPOLY]
                )
            patch = PathPatch(
                MPath(verts, codes),
                facecolor="white",
                edgecolor="none",
                hatch=hatch,
                lw=0,
            )
            patch.set_hatchcolor(CEN)
            ax.add_patch(patch)
            if clip is not None:
                patch.set_clip_path(clip)
        for p in v.d["hid"]:
            p = np.array(p) * v.s + v.off
            (ln,) = ax.plot(p[:, 0], p[:, 1], color=HID, lw=0.5, dashes=(3, 2))
            if clip is not None:
                ln.set_clip_path(clip)
        for p in v.d["vis"]:
            p = np.array(p) * v.s + v.off
            (ln,) = ax.plot(
                p[:, 0],
                p[:, 1],
                color=INK,
                lw=0.9 if v.s <= 1 else 1.2,
                solid_capstyle="round",
            )
            if clip is not None:
                ln.set_clip_path(clip)
        if v.d.get("center_marks"):
            for x, y, r, closed in v.d["circles"]:
                if closed and r >= 1.4:
                    c, k = v.P(x, y), (r + 1.8) * v.s
                    ax.plot([c[0] - k, c[0] + k], [c[1], c[1]], color=CEN, lw=0.35)
                    ax.plot([c[0], c[0]], [c[1] - k, c[1] + k], color=CEN, lw=0.35)

    def save(self, out: Path, margin=60.0):
        lo = np.min([v.box[0] for v in self.views], axis=0) - margin
        hi = np.max([v.box[1] for v in self.views], axis=0) + margin
        size = (hi - lo) / MM_PER_IN
        fig = plt.figure(figsize=size, dpi=300)
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_xlim(lo[0], hi[0])
        ax.set_ylim(lo[1], hi[1])
        ax.set_aspect("equal")
        ax.axis("off")
        for v in self.views:
            self._draw_view(ax, v)
        for d in self.dims:
            self._draw_dim(ax, d)
        fig.savefig(out, transparent=True)
        plt.close(fig)
        print("wrote", out)


def three_view(
    sheet: Sheet, top: dict, front: dict, right: dict, x0=0.0, overall=True, gap=GAP
):
    """Place top, front and right views (third angle) with the front view box at sheet (x0, 0)."""
    f = sheet.add(View(front)).place(x=x0, y=0)
    t = sheet.add(View(top))
    t.off[0] = f.off[0]
    t.place(y=f.box[1][1] + gap)
    r = sheet.add(View(right)).place(x=f.box[1][0] + gap)
    r.off[1] = f.off[1]
    if overall:
        sheet.hdim(t, t.lo[0], t.hi[0], t.hi[1], t.hi[1], t.hi[1] + 14)
        sheet.vdim(t, t.lo[1], t.hi[1], t.lo[0], t.lo[0], t.lo[0] - 14)
        sheet.vdim(f, f.lo[1], f.hi[1], f.lo[0], f.lo[0], f.lo[0] - 14)
    return t, f, r


def smallest_circle_at(view: View, x, y, tol=0.6):
    rs = [
        r
        for cx, cy, r, closed in view.d["circles"]
        if closed and abs(cx - x) < tol and abs(cy - y) < tol
    ]
    return min(rs) if rs else None


# ---------------------------------------------------------------- model sheets


def frame_sheets(model: str, out: Path):
    from rccar_mech import models

    asm, cfg = models.build(model, {})
    printed = [p for p in leaves(asm) if not name(p).startswith("ref_")]
    print(model, "printed parts:", [name(p) for p in printed])
    data = {v: project(printed, v, hidden=(v != "top")) for v in VIEWS}
    (out / f"{model}_top.json").write_text(json.dumps({"model": model, **data["top"]}))
    sheet = Sheet()
    t, _, _ = three_view(sheet, data["top"], data["front"], data["right"])
    if model == "frame_rev3":
        sx, sy = cfg["stud_x"], cfg["stud_y"]
        sheet.hdim(t, -sx, sx, sy, sy, t.lo[1] - 14)
        sheet.vdim(t, -sy, sy, sx, sx, t.hi[0] + 14)
        sheet.cut_line(t, t.lo[0] - 6, t.hi[0] + 6, sy, "A")
    sheet.save(out / f"{model}_drawing.png")
    if model == "frame_rev3":
        rev3_parts(asm, cfg, out)


def rev3_parts(asm, cfg, out: Path):
    from build123d import Compound, Keep, Location, Plane, export_stl

    parts = {name(p): p for p in leaves(asm)}
    sx, sy = cfg["stud_x"], cfg["stud_y"]

    # deck
    deck = [parts["deck"]]
    d = {v: project(deck, v, hidden=(v != "top")) for v in VIEWS}
    d["top"]["center_marks"] = True
    s = Sheet()
    t, f, r = three_view(s, d["top"], d["front"], d["right"], overall=False)
    eh, mx0, mx1 = cfg["end_half_width"], cfg["mid_x_rear"], cfg["mid_x_front"]
    s.hdim(t, mx0, mx1, t.hi[1], t.hi[1], t.hi[1] + 12)
    s.hdim(t, t.lo[0], t.hi[0], t.hi[1], t.hi[1], t.hi[1] + 26)
    s.hdim(t, -sx, sx, -sy, -sy, t.lo[1] - 14)
    s.vdim(t, t.lo[1], t.hi[1], t.lo[0], t.lo[0], t.lo[0] - 14)
    s.vdim(t, -sy, sy, sx, sx, t.hi[0] + 12)
    s.vdim(t, -eh, eh, t.hi[0], t.hi[0], t.hi[0] + 26)
    plate_lo = f.lo[1]
    s.vdim(f, plate_lo, plate_lo + cfg["deck_t"], f.hi[0], f.hi[0], f.hi[0] + 12)
    s.vdim(f, f.lo[1], f.hi[1], f.lo[0], f.lo[0], f.lo[0] - 14)
    hole = smallest_circle_at(t, sx, sy)
    if hole:
        s.leader(t, sx + hole * 0.7, sy + hole * 0.7, 16, 26, f"Ø{fmt(2 * hole)}")
    corners = [
        (x, y, rr)
        for x, y, rr, _ in d["top"]["circles"]
        if abs(rr - cfg["corner_r"]) < 0.05
    ]
    if corners:
        cx, cy, rr = max(corners, key=lambda c: (c[1], -c[0]))
        a = np.radians(135)
        s.leader(t, cx + rr * np.cos(a), cy + rr * np.sin(a), -18, 22, f"R{fmt(rr)}")
    s.save(out / "rev3_deck_drawing.png")

    # anchors side by side
    s = Sheet()
    x0 = 0.0
    for key in ("anchor_rear", "anchor_front"):
        d = {v: project([parts[key]], v, hidden=(v != "top")) for v in VIEWS}
        d["top"]["center_marks"] = True
        t, f, r = three_view(s, d["top"], d["front"], d["right"], x0=x0, gap=30)
        xs = sx if key == "anchor_front" else -sx
        s.vdim(t, -sy, sy, xs, xs, t.hi[0] + 12)
        hole = smallest_circle_at(t, xs, -sy)
        if hole:
            s.leader(t, xs + hole * 0.7, -sy - hole * 0.7, 12, -34, f"Ø{fmt(2 * hole)}")
        x0 = r.box[1][0] + 70
    s.save(out / "rev3_anchors_drawing.png")

    # section A-A at the left stud axes (y = stud_y), seen from -Y. Fasteners are not cut (drawing practice)
    plane = Plane(origin=(0, sy, 0), z_dir=(0, 1, 0))
    printed = [p for p in leaves(asm) if not name(p).startswith("ref_")]
    fasteners = [
        p
        for k, p in parts.items()
        if k.startswith(("ref_stud_", "ref_wing_")) and k.endswith(("_fl", "_rl"))
    ]
    cut = []
    for p in printed:
        c = p.split(plane, keep=Keep.TOP)
        c.label = name(p)
        c.color = getattr(p, "color", None)
        cut.append(c)
    sec = project(cut + fasteners, "front", hidden=False)
    hatches = ["////", "\\\\\\\\", "////", "\\\\\\\\"]
    cut_faces = []
    for i, c in enumerate(cut):
        for face in c.faces():
            if abs(face.center().Y - sy) < 1e-3:
                cut_faces.append(face)
                rings = [wire_pts(face.outer_wire())] + [
                    wire_pts(w) for w in face.inner_wires()
                ]
                sec["fills"].append((rings, hatches[i % len(hatches)]))
    s = Sheet()
    v = s.add(View(sec)).place(x=0, y=0)
    s.hdim(v, -sx, sx, v.hi[1], v.hi[1], v.hi[1] + 14)
    s.vdim(v, v.lo[1], v.hi[1], v.lo[0], v.lo[0], v.lo[0] - 14)
    s.label(v, (v.lo[0] + v.hi[0]) / 2, v.lo[1] - 12, "SECTION A-A")
    # detail B: the front stud, 3:1
    bx, bz, br = sx, (v.lo[1] + v.hi[1]) / 2 + 2, 22.0
    s.detail_ring(v, bx, bz, br, "B")
    det = s.add(View(sec, scale=3.0))
    det.clip = ((bx, bz), br)
    det.off = (
        np.array([v.box[1][0] + 40 + br * 3, (v.lo[1] + v.hi[1]) / 2])
        - np.array([bx, bz]) * 3
    )
    s.label(det, bx, bz - br - 4, "DETAIL B  3:1")
    s.save(out / "rev3_section_drawing.png")

    # cut parts for the shaded section render (render_cad.py format)
    sp = out / "section_parts"
    sp.mkdir(exist_ok=True)
    manifest = []
    for i, p in enumerate(cut + fasteners):
        fn = f"{i:03d}_{name(p)}.stl"
        export_stl(p, str(sp / fn), tolerance=0.05, angular_tolerance=0.2)
        manifest.append({"file": fn, "label": name(p), "color": None})
    # the cut faces as one mesh, a little in front of the cut plane: section color in the render
    export_stl(
        Compound(cut_faces).moved(Location((0, -0.05, 0))),
        str(sp / "cut_faces.stl"),
        tolerance=0.05,
    )
    manifest.append({"file": "cut_faces.stl", "label": "section_face", "color": None})
    (sp / "manifest.json").write_text(json.dumps(manifest, indent=1))


def compare(out: Path):
    """Top views of the three frames at one scale, side by side, on one car centerline (y = 0)."""
    s = Sheet()
    x = 0.0
    for model in ("frame_rev1", "frame_rev2", "frame_rev3"):
        data = json.loads((out / f"{model}_top.json").read_text())
        v = s.add(View(data)).place(x=x)
        s.hdim(v, v.lo[0], v.hi[0], v.hi[1], v.hi[1], v.hi[1] + 12)
        s.vdim(v, v.lo[1], v.hi[1], v.hi[0], v.hi[0], v.hi[0] + 14)
        s.label(
            v,
            (v.lo[0] + v.hi[0]) / 2,
            v.lo[1] - 12,
            model.replace("frame_", ""),
            size=FS + 8,
        )
        x = v.box[1][0] + GAP + 25
    s.save(out / "compare_top.png")


def main(argv) -> int:
    what, out = argv[0], Path(argv[1])
    out.mkdir(parents=True, exist_ok=True)
    if what == "compare":
        compare(out)
    else:
        frame_sheets(what, out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
