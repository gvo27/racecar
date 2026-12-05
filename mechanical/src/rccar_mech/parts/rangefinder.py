"""Rangefinder seat on the front anchor (issue #35): the X layout along the car, the reference body and the shelf
extension. Car frame: X forward, Y left, Z up. The rangefinder lies with its lens face forward, its body centered on
y = 0, its header tab on the side cfg["rf_header_side"] (+1 = left)."""

import math
from dataclasses import dataclass

from build123d import Axis, Box, Cylinder, Plane, Polygon, Pos, Shape, extrude, fillet

from rccar_mech.gates import GateError
from rccar_mech.parts import anchor as anchor_part


@dataclass(frozen=True)
class SeatLayout:
    """X positions (car frame) of the seat. x_back and x_front: the back face and the lens face of the rangefinder.
    The shelf of the front anchor ends at shelf_front."""

    face: float  # chassis face of the front anchor (the owner shelf ends here)
    deck_end: float
    x_back: float
    x_front: float
    stop_x0: float
    stop_x1: float
    lip_x0: float
    lip_x1: float
    shelf_front: float
    by_deck: float  # the smallest x_back for the deck gap and the rear stop
    by_hand: float  # the smallest x_back for the finger room of the front wing nuts

    @property
    def extension(self) -> float:
        return max(0.0, self.shelf_front - self.face)


def _boxes_y(rf, side: int) -> list[tuple[float, float, float]]:
    """(y0, y1, x0 from the back face) of the body and of the header tab: the parts that stand above the deck top."""
    h = rf.body_y / 2
    tab = (h, h + rf.header_out) if side > 0 else (-h - rf.header_out, -h)
    return [(-h, h, 0.0), (tab[0], tab[1], rf.header_x0)]


def hand_limit(rf, lock, cfg) -> float:
    """The smallest x_back that keeps the body and the header tab out of the hand zone (wing sweep + finger room) of
    each front stud: a circle of radius wing_span / 2 + finger_room around the stud axis in the top view."""
    r = lock.wing_span / 2 + lock.finger_room
    need = -math.inf
    for x, y in anchor_part.studs_car(cfg):
        if x <= 0:
            continue
        for y0, y1, x0 in _boxes_y(rf, cfg["rf_header_side"]):
            dy = max(y0 - y, 0.0, y - y1)
            if dy < r:
                need = max(need, x + math.sqrt(r * r - dy * dy) - x0)
    return need


def layout(chassis, lock, rf, cfg) -> SeatLayout:
    """The seat as far back as the deck gap (with the rear stop) and the hand zone of the front wing nuts permit; the
    shelf ends at the front lip. This gives the shortest extension."""
    if cfg["rf_end"] != "front":
        raise GateError(f"rf_end {cfg['rf_end']!r}: the seat layout supports only the front anchor")
    face = chassis.center_x + chassis.span / 2
    deck_end = chassis.center_x + cfg["deck_length"] / 2
    fit = cfg["rf_fit"]
    by_deck = deck_end + cfg["rf_deck_gap"] + cfg["rf_stop_t"] + fit
    by_hand = hand_limit(rf, lock, cfg)
    x_back = max(by_deck, by_hand)
    x_front = x_back + rf.depth_x
    lip_x0 = x_front + fit
    lip_x1 = lip_x0 + cfg["rf_lip_t"]
    return SeatLayout(
        face=face,
        deck_end=deck_end,
        x_back=x_back,
        x_front=x_front,
        stop_x0=x_back - fit - cfg["rf_stop_t"],
        stop_x1=x_back - fit,
        lip_x0=lip_x0,
        lip_x1=lip_x1,
        shelf_front=lip_x1,
        by_deck=by_deck,
        by_hand=by_hand,
    )


def shelf_extension(chassis, seat: SeatLayout) -> Shape | None:
    """The shelf extension of the front anchor in the STL frame (the shelf goes on past the chassis face, y > 0):
    the full shelf width, the shelf thickness, nothing lower (no -Z growth)."""
    a, ext = chassis.anchor, seat.extension
    if ext <= 0:
        return None
    return Pos(0, ext / 2, -a.shelf_t / 2) * Box(a.shelf_x, ext, a.shelf_t)


def seat_solids(chassis, rf, cfg, seat: SeatLayout) -> list[Shape]:
    """The seat parts on the shelf top of the front anchor (car frame): the canal tab (fillets along X on its top
    edges), the rear stop and the front lip."""
    top = chassis.shelf_top_z
    canal_end = seat.x_front - rf.canal_len
    l, w, h = cfg["rf_tab_l"], cfg["rf_tab_w"], cfg["rf_tab_h"]
    x0 = canal_end + cfg["rf_tab_end_gap"]
    tab = Pos(x0 + l / 2, 0, top + h / 2) * Box(l, w, h)
    tab = fillet(tab.edges().filter_by(Axis.X).sort_by(Axis.Z)[-2:], cfg["rf_tab_fillet"])
    stop_h, stop_w = cfg["rf_stop_h"], cfg["rf_stop_w"]
    stop = Pos((seat.stop_x0 + seat.stop_x1) / 2, 0, top + stop_h / 2) * Box(
        seat.stop_x1 - seat.stop_x0, stop_w, stop_h
    )
    lip_h = cfg["rf_lip_h"]
    lip = Pos((seat.lip_x0 + seat.lip_x1) / 2, 0, top + lip_h / 2) * Box(seat.lip_x1 - seat.lip_x0, rf.body_y, lip_h)
    return [tab, stop, lip]


def _canal(rf, x_front: float, z_face: float, down: int) -> Shape:
    """The V canal cut into a face (top: down = 1, bottom: down = -1), open at the lens face, canal_len long."""
    wt, wb, d = rf.canal_w_top, rf.canal_w_bottom, rf.canal_d
    zf, zb = z_face, z_face - down * d
    pts = [(-wt / 2, zf + down * 0.01), (wt / 2, zf + down * 0.01), (wb / 2, zb), (-wb / 2, zb)]
    sec = Plane.YZ * Polygon(*pts, align=None)
    # explicit direction: the face normal follows the winding of the points, which differs for the top and the bottom
    return Pos(x_front - rf.canal_len, 0, 0) * extrude(sec, rf.canal_len + 0.01, dir=(1, 0, 0))


def body(chassis, rf, cfg, seat: SeatLayout) -> Shape:
    """Reference body of the rangefinder on the seat: the box, the header tab on its side, the two canals."""
    top = chassis.shelf_top_z
    b = Pos((seat.x_back + seat.x_front) / 2, 0, top + rf.height_z / 2) * Box(rf.depth_x, rf.body_y, rf.height_z)
    side = cfg["rf_header_side"]
    t = rf.header_x1 - rf.header_x0
    y = side * (rf.body_y / 2 + rf.header_out / 2)
    b += Pos(seat.x_back + (rf.header_x0 + rf.header_x1) / 2, y, top + rf.height_z / 2) * Box(
        t, rf.header_out, rf.header_h
    )
    b -= _canal(rf, seat.x_front, top + rf.height_z, 1)
    b -= _canal(rf, seat.x_front, top, -1)
    return b


# ---- latch (feature rf-latch) -----------------------------------------------------------------------------------


@dataclass(frozen=True)
class LatchLayout:
    """The latch in the car frame. x0..x1: along the car (in front of the header tab). inner_y: half the gap
    between the legs. bolt_y: |y| of the two bolts. z_flange: flange underside (the shelf top + the preload gap)."""

    x0: float
    x1: float
    inner_y: float
    outer_y: float
    bolt_y: float
    flange_y: float
    z_flange: float
    z_ceiling: float
    z_top: float
    bolt_x: float
    flange_x1: float  # the flanges go on past the lens face to the shelf front (beside the body, outside the beams)


def latch_layout(chassis, rf, bolt, cfg, seat: SeatLayout) -> LatchLayout:
    top = chassis.shelf_top_z
    x0 = seat.x_back + rf.header_x1 + cfg["latch_header_gap"]
    x1 = seat.x_front
    inner = rf.body_y / 2 + cfg["rf_fit"]
    outer = inner + cfg["latch_wall"]
    bolt_y = outer + bolt.head_r + cfg["latch_head_margin"]
    return LatchLayout(
        x0=x0,
        x1=x1,
        inner_y=inner,
        outer_y=outer,
        bolt_y=bolt_y,
        flange_y=bolt_y + cfg["latch_flange_edge"],
        z_flange=top + cfg["latch_preload"],
        z_ceiling=top + rf.height_z,
        z_top=top + rf.height_z + cfg["latch_top_t"],
        bolt_x=(x0 + seat.shelf_front) / 2,
        flange_x1=seat.shelf_front,
    )


def latch(chassis, rf, bolt, cfg, lay: LatchLayout, hole_d: float) -> Shape:
    """The latch: a bridge over the body (top plate and two legs), a flange with a bolt hole on each side, and a
    tab under the top plate in the top canal (fillets along X on its lower edges). Print it on its rear (x0) face: the
    layers then lie in YZ planes, so the flange bending and the leg tension run along the layers (mech-reviewer
    2026-12-03; upside down is the worst orientation, 271 mm2 of overhang)."""
    dx = lay.x1 - lay.x0
    xc = (lay.x0 + lay.x1) / 2
    top_plate = Pos(xc, 0, (lay.z_ceiling + lay.z_top) / 2) * Box(dx, 2 * lay.outer_y, lay.z_top - lay.z_ceiling)
    part = top_plate
    zf1 = lay.z_flange + cfg["latch_flange_t"]
    for s in (1, -1):
        leg_y = s * (lay.inner_y + lay.outer_y) / 2
        part += Pos(xc, leg_y, (lay.z_flange + lay.z_ceiling) / 2) * Box(
            dx, lay.outer_y - lay.inner_y, lay.z_ceiling - lay.z_flange
        )
        fy = s * (lay.inner_y + lay.flange_y) / 2
        fx = (lay.x0 + lay.flange_x1) / 2
        part += Pos(fx, fy, (lay.z_flange + zf1) / 2) * Box(
            lay.flange_x1 - lay.x0, lay.flange_y - lay.inner_y, zf1 - lay.z_flange
        )
    l, w, h = cfg["rf_tab_l"], cfg["rf_tab_w"], cfg["rf_tab_h"]
    tab = Pos(xc, 0, lay.z_ceiling - h / 2) * Box(l, w, h)
    tab = fillet(tab.edges().filter_by(Axis.X).sort_by(Axis.Z)[:2], cfg["rf_tab_fillet"])
    part += tab
    for s in (1, -1):
        part -= Pos(lay.bolt_x, s * lay.bolt_y, (lay.z_flange + zf1) / 2) * Cylinder(hole_d / 2, zf1 - lay.z_flange + 1)
    return part


def latch_holes(chassis, lay: LatchLayout, hole_d: float) -> list[Shape]:
    """Through holes for the latch bolts in the shelf extension (car frame)."""
    top, t = chassis.shelf_top_z, chassis.anchor.shelf_t
    return [Pos(lay.bolt_x, s * lay.bolt_y, top - t / 2) * Cylinder(hole_d / 2, t + 1) for s in (1, -1)]


def latch_grip(chassis, cfg) -> float:
    """Flange, preload gap and shelf: the stack that the bolt and the nut hold before tightening."""
    return cfg["latch_flange_t"] + cfg["latch_preload"] + chassis.anchor.shelf_t


def latch_bolt(chassis, bolt, cfg, lay: LatchLayout, y: float, length: float) -> Shape:
    """Reference envelope of one latch bolt: hex head (as its across-corners circle) on the flange, the shank, and the
    nut under the shelf."""
    z_head = lay.z_flange + cfg["latch_flange_t"]
    z_shelf = chassis.shelf_top_z - chassis.anchor.shelf_t
    ref = Pos(lay.bolt_x, y, z_head + bolt.head_k / 2) * Cylinder(bolt.head_r, bolt.head_k)
    ref += Pos(lay.bolt_x, y, z_head - length / 2) * Cylinder(bolt.thread_d / 2, length)
    ref += Pos(lay.bolt_x, y, z_shelf - bolt.nut_m / 2) * Cylinder(bolt.nut_r, bolt.nut_m)
    return ref
