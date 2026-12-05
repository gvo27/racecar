"""Write STEP (assembly with labels and colors), binary STL, SVG views and the iso PNG of one model.

STEP is the file for SolidWorks. STL is for the slicer only. Units mm, frame: docs/mechanical/conventions.md
"""

import copy
from pathlib import Path

from build123d import Compound, ExportSVG, LineType, Unit, export_step
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRepTools import BRepTools
from OCP.StlAPI import StlAPI_Writer

# viewport origins (look at the model center): X forward, Y left, Z up
VIEWS = {
    "top": ((0, 0, 1000), (1, 0, 0)),
    "front": ((1000, 0, 0), (0, 0, 1)),
    "side": ((0, 1000, 0), (0, 0, 1)),
    "iso": ((-600, -600, 500), (0, 0, 1)),
}
STL_ANGULAR = 0.1  # rad


def write_step(shape: Compound, path: Path) -> Path:
    # fixed timestamp: the same model gives the same file
    export_step(shape, path, unit=Unit.MM, timestamp="2000-01-01T00:00:00")
    return path


def write_stl(shape: Compound, path: Path, tolerance: float) -> Path:
    """Binary STL with an absolute chord tolerance in mm. The pinned build123d export_stl meshes with a relative
    tolerance (isRelative=True), so its value is not in mm (lesson 10)."""
    if not Path(path).parent.is_dir():
        raise FileNotFoundError(Path(path).parent)
    BRepTools.Clean_s(shape.wrapped)  # drop an older, coarser mesh
    BRepMesh_IncrementalMesh(shape.wrapped, tolerance, False, STL_ANGULAR, True).Perform()
    writer = StlAPI_Writer()
    writer.ASCIIMode = False
    if not writer.Write(shape.wrapped, str(path)):
        raise OSError(f"STL write failed: {path}")
    return path


def write_svg(shape: Compound, path: Path, view: str) -> Path:
    origin, up = VIEWS[view]
    c = shape.bounding_box().center()
    eye = (c.X + origin[0], c.Y + origin[1], c.Z + origin[2])
    visible, hidden = shape.project_to_viewport(eye, viewport_up=up, look_at=c)
    svg = ExportSVG(unit=Unit.MM, margin=5)
    svg.add_layer("hidden", line_color="gray", line_type=LineType.ISO_DOT)
    svg.add_layer("visible", line_color="black", line_weight=0.25)
    svg.add_shape(hidden, layer="hidden")
    svg.add_shape(visible, layer="visible")
    svg.write(path)
    return path


def copy_part(part):
    """A copy with label and color (a part put into a new Compound leaves its old parent: lesson 1)."""
    c = copy.copy(part)
    c.label, c.color = part.label, part.color
    return c


def _solid(part):
    """A part as a labeled Solid (or a Compound of its solids): the STEP writer refuses a childless Part compound."""
    solids = part.solids()
    s = copy.copy(solids[0]) if len(solids) == 1 else Compound(children=[copy.copy(x) for x in solids])
    s.label, s.color = part.label, part.color
    return s


def write_all(
    shape: Compound, out_dir, name: str, stl_tolerance: float, previews: bool = False, stl_parts: list | None = None
) -> dict:
    """STEP of the whole assembly (with the ref_ envelopes), for viewing. One STL and one STEP per part of stl_parts
    (`<name>_<label>.stl`, `<name>_<label>.step`): each part prints alone, and touching parts in one mesh are not
    watertight. Without stl_parts: `<name>.stl`."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    if stl_parts is None:
        stls = [write_stl(shape, out_dir / f"{name}.stl", stl_tolerance)]
    else:
        stls = [write_stl(p, out_dir / f"{name}_{p.label}.stl", stl_tolerance) for p in stl_parts]
    out = {"step": write_step(shape, out_dir / f"{name}.step"), "stl": stls}
    out["step_parts"] = [write_step(_solid(p), out_dir / f"{name}_{p.label}.step") for p in stl_parts or []]
    if previews:
        from rccar_mech import render

        for view in VIEWS:
            out[f"svg_{view}"] = write_svg(shape, out_dir / f"{name}_{view}.svg", view)
        out["png_iso"] = render.iso_png(shape, out_dir / f"{name}_iso.png", title=name)
        printed = [p for p in shape.children if not (p.label or "").startswith("ref_")] if shape.children else [shape]
        top = Compound(children=[copy_part(p) for p in printed], label=f"{name}_top")
        out["png_top"] = render.iso_png(
            top, out_dir / f"{name}_top.png", title=f"{name} top", tolerance=0.05, dpi=220, eye=render.TOP_EYE
        )
    return out
