"""Frame rev3: two owner anchors, four M4 studs with wing nuts, the one-piece deck and the payload. Parameters:
config/frame_rev3.toml. Plan: docs/plans/2026-11-30-mechanical-frame-rev3/README.md"""

import copy

from build123d import Box, Color, Compound, Cylinder, Pos, Shape

from rccar_mech import checks, components, params
from rccar_mech.gates import GateError
from rccar_mech.parts import anchor as anchor_part
from rccar_mech.parts import cable, payload, place
from rccar_mech.parts import deck as deck_part
from rccar_mech.parts import label as label_part

STL_TOLERANCE = 0.01
ANCHOR_COLOR = Color(0.2, 0.45, 0.85)
DECK_COLOR = Color(0.95, 0.55, 0.1)
CHASSIS_COLOR = Color(0.35, 0.35, 0.35, 0.5)
STEEL = Color(0.6, 0.6, 0.62)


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
) -> Compound:
    """The assembly. replace: label -> a replacement part, or None to remove it. extra: label -> an added part.
    Both are for the tests of the gates. load: (components, hardware facts) of the payload, or None (no payload)."""
    replace = replace or {}
    d = stud_hole_d(lock, print_cfg)
    out = []

    def add(label, make, color):
        part = replace[label] if label in replace else make()
        if part is not None:
            out.append(_named(copy.copy(part), label, color))

    for name, end in anchor_part.ends(cfg).items():
        add(f"anchor_{name}", lambda end=end: anchor_part.anchor(chassis, cfg, d, end), ANCHOR_COLOR)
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
    for label, (shape, color) in refs.items():
        add(label, lambda shape=shape: shape, color)
    for x, y in anchor_part.studs_car(cfg):
        c = anchor_part.corner(x, y)
        add(f"ref_stud_{c}", lambda x=x, y=y: stud(chassis, lock, cfg, x, y), STEEL)
        add(f"ref_wing_{c}", lambda x=x, y=y: wing(lock, x, y, top), STEEL)
    for label, part in (extra or {}).items():
        out.append(_named(copy.copy(part), label, CHASSIS_COLOR))
    return Compound(children=out, label=cfg.get("name", "frame_rev3"))


def assemble_all(comp: dict, cfg: dict, facts: dict, replace: dict | None = None, extra: dict | None = None):
    """The assembly with the payload."""
    load = (comp, facts["hardware.toml"])
    return assemble(comp["chassis"], comp["lock.deck"], cfg, facts["print.toml"], replace, extra, load)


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
