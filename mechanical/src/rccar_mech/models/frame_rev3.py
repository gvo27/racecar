"""Frame rev3: two owner anchors, four M4 studs, the deck (later features) and the payload. Parameters:
config/frame_rev3.toml. Plan: docs/plans/2026-11-30-mechanical-frame-rev3/README.md"""

import copy

from build123d import Box, Color, Compound, Cylinder, Pos, Shape

from rccar_mech import checks, components, params
from rccar_mech.parts import anchor as anchor_part

STL_TOLERANCE = 0.01
ANCHOR_COLOR = Color(0.2, 0.45, 0.85)
CHASSIS_COLOR = Color(0.35, 0.35, 0.35, 0.5)
STEEL = Color(0.6, 0.6, 0.62)
CORNERS = {(1, 1): "fl", (1, -1): "fr", (-1, 1): "rl", (-1, -1): "rr"}


def _named(shape: Shape, label: str, color: Color) -> Shape:
    shape.label, shape.color = label, color
    return shape


def resolve(cfg: dict) -> tuple[dict, dict]:
    facts = {n: params.load_facts(params.config_path(n)) for n in ("hardware.toml", "print.toml")}
    return facts, components.COMPONENTS.resolve(cfg["profile"]["components"], facts)


def stud_hole_d(lock, print_cfg: dict) -> float:
    return lock.clear_d + print_cfg["limits"]["hole_comp"]


def grip(chassis, lock, cfg: dict) -> float:
    """Shelf, deck and the washer under the wing nut."""
    return chassis.anchor.shelf_t + cfg["deck_t"] + lock.washer_t


def stud(chassis, lock, cfg: dict, x: float, y: float) -> Shape:
    """One stud: bolt head below the shelf, shank, and the washer and the hex nut on the shelf top. Round envelopes
    (across the corners of the hexagons)."""
    z_bot = chassis.shelf_top_z - chassis.anchor.shelf_t
    length = lock.length(grip(chassis, lock, cfg)) or lock.min_length(grip(chassis, lock, cfg))
    hex_r = lock.head_s / 3**0.5
    s = Pos(x, y, z_bot - lock.head_k / 2) * Cylinder(hex_r, lock.head_k)
    s += Pos(x, y, z_bot + length / 2) * Cylinder(lock.thread_d / 2, length)
    z = chassis.shelf_top_z
    s += Pos(x, y, z + lock.washer_t / 2) * Cylinder(lock.washer_od / 2, lock.washer_t)
    z += lock.washer_t
    s += Pos(x, y, z + lock.nut_m / 2) * Cylinder(lock.nut_s / 3**0.5, lock.nut_m)
    return s


def chassis_zone(chassis, cfg: dict, end: int) -> Shape:
    """The chassis and its bolts and nuts below one shelf, out to free_from_edge from the chassis face."""
    a = chassis.anchor
    d = cfg["chassis_zone_depth"]
    zone = Pos(0, -chassis.free_from_edge / 2, -a.shelf_t - d / 2) * Box(a.shelf_x, chassis.free_from_edge, d)
    zone -= anchor_part.base(a)
    return anchor_part.pose(chassis, end) * zone


def assemble(chassis, lock, cfg: dict, print_cfg: dict, anchors: dict | None = None) -> Compound:
    """The assembly. anchors: label -> a replacement part (tests of the gates)."""
    d = stud_hole_d(lock, print_cfg)
    out = []
    for name, end in anchor_part.ENDS.items():
        label = f"anchor_{name}"
        part = (anchors or {}).get(label) or anchor_part.anchor(chassis, cfg, d, end)
        out.append(_named(copy.copy(part), label, ANCHOR_COLOR))
        out.append(_named(chassis_zone(chassis, cfg, end), f"ref_chassis_zone_{name}", CHASSIS_COLOR))
    for x, y in anchor_part.studs_car(cfg):
        corner = CORNERS[(1 if x > 0 else -1, 1 if y > 0 else -1)]
        out.append(_named(stud(chassis, lock, cfg, x, y), f"ref_stud_{corner}", STEEL))
    return Compound(children=out, label="frame_rev3")


def build(cfg: dict) -> Compound:
    facts, comp = resolve(cfg)
    return assemble(comp["chassis"], comp["lock.deck"], cfg, facts["print.toml"])


def acceptance(asm: Compound, cfg: dict) -> list[checks.Finding]:
    labels = {p.label for p in checks.parts(asm)}
    need = {"anchor_front", "anchor_rear"}
    return [checks.Finding("MECH-PARTS", "error", n, "missing part") for n in sorted(need - labels)]
