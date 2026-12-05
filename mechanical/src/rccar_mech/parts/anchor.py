"""The owner anchor of rev3 (mechanical/reference/tt02_anchor_owner.stl) as a parametric solid, its pose on the car
and the stud holes. Values: the chassis component (hardware.toml [anchor_*]) and the design file.

STL frame of one anchor: shelf top at z = 0, chassis face of the legs at y = 0, the shelf to -y.
Car frame: the front anchor (end = +1) has its chassis face at x = center_x + span / 2, the rear anchor (end = -1)
at x = center_x - span / 2. Both shelves point to the car center.
"""

from build123d import Box, Cylinder, Location, Pos, Rot, Shape

ENDS = {"front": 1, "rear": -1}
CORNERS = {(1, 1): "fl", (1, -1): "fr", (-1, 1): "rl", (-1, -1): "rr"}  # (sign x, sign y) -> name


def corner(x: float, y: float) -> str:
    """The corner name of a car-frame point (fl, fr, rl, rr)."""
    return CORNERS[(1 if x > 0 else -1, 1 if y > 0 else -1)]


def base(a) -> Shape:
    """The owner anchor without additions, in the STL frame."""
    shelf = Pos(0, -a.shelf_y / 2, -a.shelf_t / 2) * Box(a.shelf_x, a.shelf_y, a.shelf_t)
    leg_w, leg_h = a.leg_x1 - a.leg_x0, a.depth - a.shelf_t
    for sx in (1, -1):
        xc = sx * (a.leg_x0 + a.leg_x1) / 2
        shelf += Pos(xc, -a.leg_t / 2, -a.shelf_t - leg_h / 2) * Box(leg_w, a.leg_t, leg_h)
        shelf -= Pos(sx * a.hole_x, -a.leg_t / 2, a.hole_z) * Rot(90, 0, 0) * Cylinder(a.hole_d / 2, a.leg_t)
    return shelf


def pose(chassis, end: int) -> Location:
    """STL frame -> car frame. The shelf (-y in the STL frame) points to the car center."""
    x = chassis.center_x + end * chassis.span / 2
    return Pos(x, 0, chassis.shelf_top_z) * Rot(0, 0, -90 * end)


def ends(cfg: dict) -> dict[str, int]:
    """The anchors of the model (design file `ends`, for example ["front", "rear"])."""
    return {n: ENDS[n] for n in cfg["ends"]}


def studs_car(cfg: dict) -> list[tuple[float, float]]:
    """(x, y) of the studs in the car frame (design file: stud_x, stud_y), two at each anchor of the model."""
    return [(e * cfg["stud_x"], s * cfg["stud_y"]) for e in ends(cfg).values() for s in (1, -1)]


def studs_stl(cfg: dict, chassis, end: int) -> list[tuple[float, float]]:
    """(x, y) of the two studs of one anchor in its STL frame."""
    inv = pose(chassis, end).inverse()
    out = []
    for x, y in studs_car(cfg):
        if x * end > 0:
            p = inv * Pos(x, y, 0)
            out.append((p.position.X, p.position.Y))
    return sorted(out)


def stud_cutters(a, pts, d: float) -> list[Shape]:
    """Through cylinders in the shelf (STL frame) at the stud points."""
    return [Pos(x, y, -a.shelf_t / 2) * Cylinder(d / 2, a.shelf_t) for x, y in pts]


def anchor(chassis, cfg: dict, hole_d: float, end: int, extension: Shape | None = None) -> Shape:
    """One anchor in the car frame with its two stud holes (diameter hole_d). extension: a shelf extension in the STL
    frame (past the chassis face), or None."""
    a = chassis.anchor
    part = base(a)
    if extension is not None:
        part += extension
    for c in stud_cutters(a, studs_stl(cfg, chassis, end), hole_d):
        part -= c
    return pose(chassis, end) * part
