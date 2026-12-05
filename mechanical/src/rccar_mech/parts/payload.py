"""Payload of the rev3 deck: board standoffs, the lidar seat, and the reference envelopes of the boards, the lidar
and the lidar screws. Values: the components and the design file. Car frame, z_top = deck top."""

import math

from build123d import Box, Cylinder, Pos, Shape

from rccar_mech.parts import place, turn_point


def mount_points(board, x: float, y: float, rot: float) -> list[tuple[float, float, float]]:
    """Car-frame (x, y, d) of the board holes."""
    out = []
    for px, py, d in board.holes:
        tx, ty = turn_point(px, py, rot)
        out.append((x + tx, y + ty, d))
    return out


def standoffs(points, z_top: float, height: float, od: float, hole_d: float, depth: float) -> tuple[list, list]:
    """(solids, cutters): a standoff at each point from the deck top up, and a blind hole down from its top."""
    solids = [Pos(px, py, z_top + height / 2) * Cylinder(od / 2, height) for px, py, _ in points]
    cuts = [Pos(px, py, z_top + height - depth / 2) * Cylinder(hole_d / 2, depth) for px, py, _ in points]
    return solids, cuts


def board_ref(board, standoff_od: float) -> Shape:
    """A board in its own frame (bottom at z = 0): the slab with its holes, the part envelope above, the solder
    envelope below (open around the standoffs), and the port overhang at +y."""
    t = board.thickness
    slab = Pos(0, 0, t / 2) * Box(board.width, board.length, t)
    below = Pos(0, 0, -board.bottom / 2) * Box(board.width, board.length, board.bottom)
    for hx, hy, hd in board.holes:
        slab -= Pos(hx, hy, t / 2) * Cylinder(hd / 2, t)
        below -= Pos(hx, hy, -board.bottom / 2) * Cylinder(standoff_od / 2, board.bottom)
    top = Pos(0, board.port_overhang / 2, t + board.top / 2) * Box(
        board.width, board.length + board.port_overhang, board.top
    )
    return slab + below + top


def lidar_ear_points(lidar, x: float, y: float, yaw: float) -> list[tuple[float, float]]:
    """Car-frame centers of the two ear holes. yaw: the direction of the lidar arrow (degrees from +X). The ears
    point to the left and the right of the arrow."""
    a = math.radians(yaw + 90)
    h = lidar.ear_spacing / 2
    return [(x + s * h * math.cos(a), y + s * h * math.sin(a)) for s in (1, -1)]


def lidar_ref(lidar, x: float, y: float, yaw: float, z_seat: float) -> Shape:
    """The lidar body (box envelope) and the ear plate, with the countersink envelope of each ear hole."""
    body = Pos(0, 0, lidar.height / 2) * Box(lidar.body, lidar.body, lidar.height)
    ear = Pos(0, 0, lidar.ear_t / 2) * Box(lidar.ear_w, 2 * lidar.ear_reach, lidar.ear_t)
    for s in (1, -1):
        ear -= Pos(0, s * lidar.ear_spacing / 2, lidar.ear_t / 2) * Cylinder(lidar.ear_csk_d / 2, lidar.ear_t)
    return place(x, y, z_seat, yaw) * (body + ear)


def lidar_screw(screw, length: float, x: float, y: float, z_ear_top: float) -> Shape:
    """A countersunk screw envelope: the head in the ear countersink, the shank down into the deck."""
    s = Pos(x, y, z_ear_top - screw.head_k / 2) * Cylinder(screw.head_d / 2, screw.head_k)
    s += Pos(x, y, z_ear_top - length / 2) * Cylinder(screw.thread_d / 2, length)
    return s


def lidar_screw_length(screw, lidar, cfg) -> float | None:
    """The shortest store length that engages the insert by screw_engage and does not reach the deck bottom."""
    for x in sorted(screw.lengths):
        below = x - lidar.ear_t
        if below >= cfg["screw_engage"] and below <= cfg["deck_t"]:
            return x
    return None
