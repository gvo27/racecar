"""The one-piece deck on two anchors: plate outline, stud holes (round at the front, slots along X at the rear) and the
pockets that clear the stud nuts. Values: the design file and the lock component. Car frame, z0 = deck bottom."""

from build123d import Axis, Box, Cylinder, Pos, Shape, SlotCenterToCenter, extrude, fillet


def _rect(x0, x1, y0, y1, z0, t) -> Shape:
    return Pos((x0 + x1) / 2, (y0 + y1) / 2, z0 + t / 2) * Box(x1 - x0, y1 - y0, t)


def outline(cfg: dict, z0: float) -> Shape:
    """Narrow ends over the anchors and a wide middle between the wheels. Vertical edges get the corner radius."""
    t, half = cfg["deck_t"], cfg["deck_length"] / 2
    e, m = cfg["end_half_width"], cfg["mid_half_width"]
    plate = _rect(-half, half, -e, e, z0, t)
    plate += _rect(cfg["mid_x_rear"], cfg["mid_x_front"], -m, m, z0, t)
    return fillet(plate.edges().filter_by(Axis.Z), radius=cfg["corner_r"])


def _stadium(x: float, y: float, z: float, length: float, d: float, h: float) -> Shape:
    """A slot along X (length = end to end), or a cylinder when the length equals d."""
    if length - d <= 1e-9:
        return Pos(x, y, z + h / 2) * Cylinder(d / 2, h)
    return extrude(Pos(x, y, z) * SlotCenterToCenter(length - d, d), amount=h)


def hole_d(lock, print_cfg: dict) -> float:
    return lock.clear_d + print_cfg["limits"]["hole_comp"]


def pocket(lock, cfg: dict, print_cfg: dict) -> tuple[float, float]:
    """(diameter, depth) of the pocket under a stud hole: the stud washer and nut with the pocket gaps."""
    nut_e = lock.nut_s * 2 / 3**0.5
    d = max(lock.washer_od, nut_e) + 2 * cfg["pocket_gap"] + print_cfg["limits"]["hole_comp"]
    return d, lock.washer_t + lock.nut_m + cfg["pocket_gap_z"]


def slot_play(x: float, cfg: dict) -> float:
    """Free travel along X of a stud in its deck hole: 0 at the front (round holes), span_tol at the rear."""
    return 0.0 if x > 0 else cfg["span_tol"]


def stud_cuts(cfg: dict, lock, print_cfg: dict, studs, z0: float) -> list[Shape]:
    d = hole_d(lock, print_cfg)
    pd, depth = pocket(lock, cfg, print_cfg)
    out = []
    for x, y in studs:
        play = 2 * slot_play(x, cfg)
        out.append(_stadium(x, y, z0, d + play, d, cfg["deck_t"]))
        out.append(_stadium(x, y, z0, pd + play, pd, depth))
    return out


def deck(cfg: dict, lock, print_cfg: dict, studs, z0: float) -> Shape:
    plate = outline(cfg, z0)
    for c in stud_cuts(cfg, lock, print_cfg, studs, z0):
        plate -= c
    return plate
