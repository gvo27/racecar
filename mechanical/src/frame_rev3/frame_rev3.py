"""Frame rev3: two owner anchors, four M4 studs with wing nuts, the one-piece deck and the payload. Parameters:
config/frame_rev3.toml. Plan: docs/plans/2026-11-30-mechanical-frame-rev3/README.md"""

import copy
from dataclasses import dataclass

from build123d import Box, Color, Compound, Cylinder, Pos, Rot, Shape

from rccar_mech import checks, components, export, params, refs, render
from rccar_mech.frame_gates import as_shape, by_label
from rccar_mech.gates import GateError
from rccar_mech.parts import anchor as anchor_part
from rccar_mech.parts import cable, payload, place
from rccar_mech.parts import deck as deck_part
from rccar_mech.parts import label as label_part
from rccar_mech.parts import rangefinder as rf_part

STL_TOLERANCE = 0.01
ANCHOR_COLOR = Color(0.2, 0.45, 0.85)
DECK_COLOR = Color(0.95, 0.55, 0.1)
CHASSIS_COLOR = Color(0.35, 0.35, 0.35, 0.5)
STEEL = Color(0.6, 0.6, 0.62)
RANGEFINDER_COLOR = Color(0.15, 0.15, 0.15, 0.6)
LATCH_COLOR = Color(0.3, 0.7, 0.35)


def _named(shape: Shape, label: str, color: Color) -> Shape:
    shape.label, shape.color = label, color
    return shape


def resolve(cfg: dict) -> tuple[dict, dict]:
    facts = {n: params.load_facts(params.config_path(n)) for n in ("hardware.toml", "print.toml")}
    return facts, components.COMPONENTS.resolve(cfg["profile"]["components"], facts)


def stud_hole_d(lock, print_cfg: dict) -> float:
    return deck_part.hole_d(lock, print_cfg)


def grip(chassis, lock, cfg: dict) -> float:
    """Head washer, shelf, deck and the washer under the wing nut."""
    return lock.head_washer_t + chassis.anchor.shelf_t + cfg["deck_t"] + lock.top_washer_t


def bolt_length(chassis, lock, cfg: dict) -> float:
    """The store length for the grip. Without one: the longest store length (the gate reports it)."""
    return lock.length(grip(chassis, lock, cfg)) or max(lock.lengths)


def stud(chassis, lock, cfg: dict, x: float, y: float) -> Shape:
    """One stud: washer and bolt head below the shelf, shank, and the washer and the hex nut on the shelf top. Round
    envelopes (across the corners of the hexagons)."""
    z_bot = chassis.shelf_top_z - chassis.anchor.shelf_t
    length = bolt_length(chassis, lock, cfg)
    hex_r = lock.head_s / 3**0.5
    s = Pos(x, y, z_bot - lock.head_washer_t / 2) * Cylinder(lock.head_washer_od / 2, lock.head_washer_t)
    z_head = z_bot - lock.head_washer_t  # head top
    s += Pos(x, y, z_head - lock.head_k / 2) * Cylinder(hex_r, lock.head_k)
    s += Pos(x, y, z_head + length / 2) * Cylinder(lock.thread_d / 2, length)
    z = chassis.shelf_top_z
    s += Pos(x, y, z + lock.washer_t / 2) * Cylinder(lock.washer_od / 2, lock.washer_t)
    z += lock.washer_t
    s += Pos(x, y, z + lock.nut_m / 2) * Cylinder(lock.nut_s / 3**0.5, lock.nut_m)
    return s


def wing(lock, x: float, y: float, z_deck_top: float) -> Shape:
    """The washer and the wing nut envelope on the deck top (rings around the shank)."""
    w = Pos(x, y, z_deck_top + lock.top_washer_t / 2) * (
        Cylinder(lock.top_washer_od / 2, lock.top_washer_t) - Cylinder(lock.thread_d / 2, lock.top_washer_t)
    )
    z = z_deck_top + lock.top_washer_t
    w += Pos(x, y, z + lock.wing_h / 2) * (
        Cylinder(lock.wing_span / 2, lock.wing_h) - Cylinder(lock.thread_d / 2, lock.wing_h)
    )
    return w


def chassis_zone(chassis, cfg: dict, end: int) -> Shape:
    """The chassis and its bolts and nuts below one shelf, out to free_from_edge from the chassis face."""
    a = chassis.anchor
    d = cfg["chassis_zone_depth"]
    zone = Pos(0, -chassis.free_from_edge / 2, -a.shelf_t - d / 2) * Box(a.shelf_x, chassis.free_from_edge, d)
    zone -= anchor_part.base(a)
    return anchor_part.pose(chassis, end) * zone


def deck(chassis, lock, cfg: dict, print_cfg: dict) -> Shape:
    return deck_part.deck(cfg, lock, print_cfg, anchor_part.studs_car(cfg), chassis.shelf_top_z)


def assemble(
    chassis,
    lock,
    cfg: dict,
    print_cfg: dict,
    replace: dict | None = None,
    extra: dict | None = None,
    load: tuple[dict, dict] | None = None,
    seat: "Seat | None" = None,
) -> Compound:
    """The assembly. replace: label -> a replacement part, or None to remove it. extra: label -> an added part.
    Both are for the tests of the gates. load: (components, hardware facts) of the payload, or None (no payload).
    seat: the rangefinder seat (the anchor cfg["rf_end"] gets the shelf extension and the seat parts), or None."""
    replace = replace or {}
    d = stud_hole_d(lock, print_cfg)
    out = []

    def add(label, make, color):
        part = replace[label] if label in replace else make()
        if part is not None:
            out.append(_named(copy.copy(part), label, color))

    for name, end in anchor_part.ends(cfg).items():
        has_seat = seat is not None and name == cfg.get("rf_end")
        add(
            f"anchor_{name}",
            lambda end=end, s=has_seat: seat_anchor(chassis, cfg, d, end, seat if s else None),
            ANCHOR_COLOR,
        )
        add(f"ref_chassis_zone_{name}", lambda end=end: chassis_zone(chassis, cfg, end), CHASSIS_COLOR)
    top = chassis.shelf_top_z + cfg["deck_t"]
    adds, cuts, refs = payload_parts(load[0], cfg, load[1], top) if load else ([], [], {})
    if load and cfg.get("cable_holes"):
        cuts += cable.cutters(cfg, load[0], print_cfg, chassis.shelf_top_z)
    if load:
        cuts += [label_part.cutter(lb, cfg, top) for lb in cfg.get("labels", [])]

    def make_deck():
        d = deck(chassis, lock, cfg, print_cfg)
        for a in adds:
            d += a
        for c in cuts:
            d -= c
        return d

    add("deck", make_deck, DECK_COLOR)
    if seat is not None:
        add("ref_rangefinder", lambda: rf_part.body(chassis, seat.rf, cfg, seat.layout), RANGEFINDER_COLOR)
        if seat.latch is not None:
            lay, b = seat.latch, seat.bolt
            add("latch", lambda: rf_part.latch(chassis, seat.rf, b, cfg, lay, seat.hole_d), LATCH_COLOR)
            length = b.length(rf_part.latch_grip(chassis, cfg)) or max(b.lengths)
            for s, c in ((1, "l"), (-1, "r")):
                add(
                    f"ref_latch_bolt_{c}",
                    lambda s=s: rf_part.latch_bolt(chassis, b, cfg, lay, s * lay.bolt_y, length),
                    STEEL,
                )
    for label, (shape, color) in refs.items():
        add(label, lambda shape=shape: shape, color)
    for x, y in anchor_part.studs_car(cfg):
        c = anchor_part.corner(x, y)
        add(f"ref_stud_{c}", lambda x=x, y=y: stud(chassis, lock, cfg, x, y), STEEL)
        add(f"ref_wing_{c}", lambda x=x, y=y: wing(lock, x, y, top), STEEL)
    for label, part in (extra or {}).items():
        out.append(_named(copy.copy(part), label, CHASSIS_COLOR))
    return Compound(children=out, label=cfg.get("name", "frame_rev3"))


def seat_layout(comp: dict, cfg: dict) -> rf_part.SeatLayout | None:
    """The rangefinder seat layout, or None when the profile has no rangefinder role."""
    if "rangefinder" not in comp:
        return None
    return rf_part.layout(comp["chassis"], comp["lock.deck"], comp["rangefinder"], cfg)


@dataclass(frozen=True)
class Seat:
    """The rangefinder seat of the assembly: the rangefinder and the latch bolt components, the seat and latch layouts
    and the latch bolt hole diameter."""

    rf: object
    layout: rf_part.SeatLayout
    bolt: object = None
    latch: rf_part.LatchLayout | None = None
    hole_d: float = 0.0


def seat_of(comp: dict, cfg: dict, print_cfg: dict) -> Seat | None:
    lay = seat_layout(comp, cfg)
    if lay is None:
        return None
    bolt = comp.get("bolt.latch")
    if bolt is None:
        return Seat(comp["rangefinder"], lay)
    latch = rf_part.latch_layout(comp["chassis"], comp["rangefinder"], bolt, cfg, lay)
    hole_d = bolt.clear_d + print_cfg["limits"]["hole_comp"]
    return Seat(comp["rangefinder"], lay, bolt, latch, hole_d)


def seat_anchor(chassis, cfg: dict, hole_d: float, end: int, seat: Seat | None) -> Shape:
    """One anchor; with a seat: the shelf extension and the seat parts on its shelf top."""
    if seat is None:
        return anchor_part.anchor(chassis, cfg, hole_d, end)
    part = anchor_part.anchor(chassis, cfg, hole_d, end, rf_part.shelf_extension(chassis, seat.layout))
    for s in rf_part.seat_solids(chassis, seat.rf, cfg, seat.layout):
        part += s
    if seat.latch is not None:
        for h in rf_part.latch_holes(chassis, seat.latch, seat.hole_d):
            part -= h
    return part


def assemble_all(comp: dict, cfg: dict, facts: dict, replace: dict | None = None, extra: dict | None = None):
    """The assembly with the payload (and the rangefinder seat, if the profile has the role)."""
    load = (comp, facts["hardware.toml"])
    seat = seat_of(comp, cfg, facts["print.toml"])
    return assemble(comp["chassis"], comp["lock.deck"], cfg, facts["print.toml"], replace, extra, load, seat)


def build_from(cfg: dict, facts: dict, comp: dict) -> Compound:
    """The assembly from given facts and components (MECH-RANGE rebuilds the model at the ends of assumed ranges)."""
    return assemble_all(comp, cfg, facts)


def build(cfg: dict) -> Compound:
    facts, comp = resolve(cfg)
    have = [r for r in PAYLOAD_ROLES if r in comp]
    if have and len(have) != len(PAYLOAD_ROLES):
        missing = [r for r in PAYLOAD_ROLES if r not in comp]
        raise GateError(f"the profile has part of the payload roles, missing {missing}")
    if have:
        return assemble_all(comp, cfg, facts)
    return assemble(comp["chassis"], comp["lock.deck"], cfg, facts["print.toml"])


def acceptance(asm: Compound, cfg: dict) -> list[checks.Finding]:
    labels = {p.label for p in checks.parts(asm)}
    need = {f"anchor_{n}" for n in cfg["ends"]} | {"deck"}
    return [checks.Finding("MECH-PARTS", "error", n, "missing part") for n in sorted(need - labels)]


# ---- payload ------------------------------------------------------------------------------------------------------

PAYLOAD_ROLES = ("board.power", "board.compute", "sensor.lidar", "screw.lidar", "connector.cable", "connector.usb_eth")
BOARD_COLOR = Color(0.2, 0.55, 0.2, 0.45)
LIDAR_COLOR = Color(0.6, 0.2, 0.6, 0.45)


def payload_parts(comp: dict, cfg: dict, hw: dict, z_top: float) -> tuple[list, list, dict]:
    """(deck additions, deck cutters, reference parts): board standoffs with insert or pilot holes, lidar insert
    holes, and the envelopes of the boards, the lidar and its screws."""
    f = hw["fasteners"]
    adds, cuts, refs = [], [], {}
    for role, key, hole, depth in (
        ("board.power", "pcb", f["m3_insert_hole"], f["m3_insert_depth"]),
        ("board.compute", "pi", f["m25_pilot"], f["m25_pilot_depth"]),
    ):
        b = comp[role]
        x, y, rot, h, od = (cfg[f"{key}_{k}"] for k in ("x", "y", "rot", "standoff_h", "standoff_od"))
        s, c = payload.standoffs(payload.mount_points(b, x, y, rot), z_top, h, od, hole, depth)
        adds += s
        cuts += c
        refs[f"ref_{b.name}"] = (place(x, y, z_top + h, rot) * payload.board_ref(b, od), BOARD_COLOR)
    lid, sc = comp["sensor.lidar"], comp["screw.lidar"]
    lx, ly, yaw = cfg["lidar_x"], cfg["lidar_y"], cfg["lidar_yaw"]
    refs["ref_lidar"] = (payload.lidar_ref(lid, lx, ly, yaw, z_top), LIDAR_COLOR)
    length = payload.lidar_screw_length(sc, lid, cfg) or max(sc.lengths)
    for i, (x, y) in enumerate(payload.lidar_ear_points(lid, lx, ly, yaw), start=1):
        cuts.append(Pos(x, y, z_top - cfg["deck_t"] / 2) * Cylinder(sc.insert_d / 2, cfg["deck_t"]))
        refs[f"ref_screw_lidar_{i}"] = (payload.lidar_screw(sc, length, x, y, z_top + lid.ear_t), STEEL)
    return adds, cuts, refs


# ---- dimensioned views for the owner check (make mech-build: <model>_<view>_iso.png) -----------------------------
WASHER_EYE = (-1.0, -0.5, -0.3)  # from the car center, a little below the shelf: the inner face of the right leg


def _car(loc, x: float, y: float, z: float) -> tuple[float, float, float]:
    p = (loc * Pos(x, y, z)).position
    return (p.X, p.Y, p.Z)


def washer_view(asm: Compound, cfg: dict) -> render.DimView:
    """The front anchor with the anchor-to-chassis washers and the values that set the shelf raise (the rear anchor
    is the same part, turned)."""
    _, comp = resolve(cfg)
    ch = comp["chassis"]
    a, o, m = ch.anchor, ch.owner_anchor, ch.washer_margin
    r, t = ch.bolt_washer_od / 2, ch.bolt_washer_t
    loc = anchor_part.pose(ch, anchor_part.ENDS["front"])
    x, y, hz, under, bottom = a.hole_x, -a.leg_t - t, a.hole_z, -a.shelf_t, -a.depth
    # the right leg (STL +x) only: car y < 0
    full = by_label(asm)["anchor_front"]
    b = full.bounding_box()
    crop = Pos((b.min.X + b.max.X) / 2, -(x + 30) / 2, (b.min.Z + b.max.Z) / 2) * Box(
        b.size.X + 1, x + 30, b.size.Z + 1
    )
    part = _named(as_shape(full.intersect(crop)), "anchor_front_right", ANCHOR_COLOR)
    w = loc * Pos(x, -a.leg_t - t / 2, hz) * Rot(90, 0, 0) * Cylinder(r, t)
    washer = _named(w, "ref_bolt_washer", STEEL)
    below = hz - bottom  # car-frame offsets: -Z below the leg, -Y outside the leg, +Y inside
    out = a.leg_x1 - x
    dims = [
        render.Dim(
            _car(loc, x - r, y, hz), _car(loc, x + r, y, hz), f"washer OD {2 * r:.1f}", (0, 0, -below - 5), (0, 0, -3)
        ),
        render.Dim(
            _car(loc, x + r, y, hz),
            _car(loc, a.leg_x1, y, hz),
            f"edge {out - r:.1f} (min {m:.1f})",
            (0, 0, -r - 2),
            (0, 0, -3),
        ),
        render.Dim(
            _car(loc, x, y, hz + r),
            _car(loc, x, y, under),
            f"margin {under - hz - r:.1f} (min {m:.1f})",
            (0, -out - 5, 0),
            (0, 0, 4),
        ),
        render.Dim(
            _car(loc, x, y, hz),
            _car(loc, x, y, under),
            f"hole to shelf underside {under - hz:.1f} = owner {-o.shelf_t - o.hole_z:.1f} + raise {ch.shelf_raise:.1f}",
            (0, -out - 16, 0),
        ),
        render.Dim(
            _car(loc, x, y, hz),
            _car(loc, x, y, bottom),
            f"hole to leg bottom {below:.1f} (owner {o.hole_z + o.depth:.1f}): no -Z",
            (0, a.leg_x1 - a.leg_x0 + 2, 0),
        ),
    ]
    shape = Compound(children=[part, washer], label="anchor_washer")
    title = (
        f"front anchor, chassis washers {ch.bolt_washer_od:.0f} mm (DIN 433 M4): shelf raise {ch.shelf_raise:.1f} mm"
    )
    return render.DimView("anchor_washer", shape, dims, WASHER_EYE, title)


RANGEFINDER_EYE = (1.0, 0.9, 0.7)  # from the front left, above: the header tab side, the latch and the lip


def rangefinder_view(asm: Compound, cfg: dict) -> render.DimView | None:
    """The front anchor with the rangefinder seat and the latch, and the values of the seat layout."""
    facts, comp = resolve(cfg)
    seat = seat_of(comp, cfg, facts["print.toml"])
    if seat is None or seat.latch is None:
        return None
    ch, rf, lay, lt = comp["chassis"], seat.rf, seat.layout, seat.latch
    top = ch.shelf_top_z
    keep = ("anchor_front", "latch", "ref_rangefinder", "ref_latch_bolt_l", "ref_latch_bolt_r")
    parts = [export.copy_part(p) for p in asm.children if p.label in keep]
    why = "finger room of the wing nuts" if lay.by_hand >= lay.by_deck else "deck gap"
    side = cfg["rf_header_side"]
    y_h = side * (rf.body_y / 2 + rf.header_out)
    x_h = lay.x_back + rf.header_x1
    lens_bottom = (rf.height_z - rf.lens_d) / 2
    half = ch.anchor.shelf_x / 2
    dims = [
        render.Dim(
            (lay.face, -half, top),
            (lay.shelf_front, -half, top),
            f"extension {lay.extension:.1f} (shortest: {why})",
            (0, -10, 0),
        ),
        render.Dim(
            (lay.deck_end, 0, top),
            (lay.stop_x0, 0, top),
            f"deck end to rear stop {lay.stop_x0 - lay.deck_end:.1f} (min {cfg['rf_deck_gap']:.1f})",
            (0, 0, 32),
        ),
        render.Dim(
            (x_h, y_h, lt.z_top),
            (lt.x0, y_h, lt.z_top),
            f"header gap {lt.x0 - x_h:.1f} ({cfg['latch_header_gap_min']:.0f} to {cfg['latch_header_gap_max']:.0f})",
            (0, 0, 8),
        ),
        render.Dim(
            (lay.lip_x1, -10, top),
            (lay.lip_x1, -10, top + cfg["rf_lip_h"]),
            f"lip {cfg['rf_lip_h']:.1f} (lens bottom {lens_bottom:.1f})",
            (8, 0, 0),
            (6, 0, 0),
        ),
        render.Dim(
            (lt.flange_x1, -lt.flange_y, top),
            (lt.flange_x1, -lt.flange_y, lt.z_flange),
            f"preload {lt.z_flange - top:.1f}",
            (6, -4, 0),
            (4, -4, -3),
        ),
        render.Dim(
            (lay.x_front - rf.canal_len + cfg["rf_tab_end_gap"], 0, top),
            (lay.x_front - rf.canal_len + cfg["rf_tab_end_gap"] + cfg["rf_tab_l"], 0, top),
            f"tab {cfg['rf_tab_l']:.2f} x {cfg['rf_tab_w']:.2f} x {cfg['rf_tab_h']:.1f} (top and bottom canal)",
            (0, 0, -14),
        ),
    ]
    title = "front anchor: rangefinder seat and latch (proposal)"
    return render.DimView("rangefinder", Compound(children=parts, label="rangefinder"), dims, RANGEFINDER_EYE, title)


def dimension_views(asm: Compound, cfg: dict) -> list[render.DimView]:
    views = [washer_view(asm, cfg), rangefinder_view(asm, cfg)]
    return [v for v in views if v is not None]


def system_view(asm: Compound, cfg: dict) -> Compound:
    """The full system for human viewing (owner 2026-12-05): the assembly on the staged chassis of refs.py (tyres,
    battery and holder, motor barrel). The gates do not see the staged chassis. No body posts: rev3 does not use them,
    and their assumed positions go through the shelves (plan README of rev3)."""
    hw = params.load_facts(params.config_path("hardware.toml"))
    chassis = [p for p in refs.chassis(hw) if not p.label.startswith("ref_body_post_")]
    staged = [*refs.wheels(hw, steer_margin=False), *chassis, refs.motor_barrel(hw)]
    return Compound(
        children=[export.copy_part(p) for p in asm.children] + staged, label=f"{cfg.get('name', 'frame_rev3')}_system"
    )
