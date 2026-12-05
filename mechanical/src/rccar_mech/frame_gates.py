"""Gates of a frame on the owner anchors (first design: frame_rev3). They read the parts of the assembly by label and the facts of the components.
Expected values come from the facts, the owner STL and the design file, never from the layout code of the model.

Labels: anchor_front, anchor_rear, deck (printed), ref_chassis_zone_<front|rear> (chassis and its bolts and nuts
below the shelf), ref_stud_<fl|fr|rl|rr> (bolt, washer and nut on the shelf), ref_wing_<corner> (washer and wing nut
on the deck).
"""

import math
import re
from collections import deque

import numpy as np
import trimesh
from build123d import Axis, Box, Compound, Cylinder, Face, Plane, Pos, Rot, Shape, Vector, Wire, extrude

from rccar_mech import checks, meshdist, params
from rccar_mech.gates import REGISTRY, NotChecked
from rccar_mech.parts import anchor as anchor_part
from rccar_mech.parts import label as label_part
from rccar_mech.parts import payload

MODEL_MESH_TOL = 0.001  # mm: chord tolerance of the model mesh in a comparison with an STL
NUM_TOL = 1e-3  # mm


def _err(gate, where, msg):
    return checks.Finding(gate, "error", where, msg)


def _area(shapes) -> float:
    if shapes is None:
        return 0.0
    if isinstance(shapes, Shape):
        return shapes.area
    return sum(x.area for x in shapes)


def as_shape(x) -> Shape | None:
    """The result of a boolean as one shape (a ShapeList becomes a Compound), or None."""
    if x is None or isinstance(x, Shape):
        return x
    items = list(x)
    return Compound(items) if items else None


BIG = 1000.0  # mm: larger than any part of the car


def box_cut(shape, x=(-BIG, BIG), y=(-BIG, BIG), z=(-BIG, BIG)) -> Shape | None:
    """The part of a shape inside an axis-aligned box (x, y, z: (min, max)), or None."""
    size = (x[1] - x[0], y[1] - y[0], z[1] - z[0])
    return as_shape(shape.intersect(Pos(sum(x) / 2, sum(y) / 2, sum(z) / 2) * Box(*size)))


def vertical_holes(shape) -> list:
    """The holes of a shape with a vertical axis (none for a None shape)."""
    if shape is None:
        return []
    return [h for h in checks.holes(shape) if abs(abs(h.axis[2]) - 1) < 1e-6]


def by_label(asm) -> dict[str, Shape]:
    return {p.label: p for p in checks.parts(asm)}


# ---- MECH-ANCHOR ----------------------------------------------------------------------------------------------


def stl_tolerance(ref: trimesh.Trimesh, a) -> tuple[float, float]:
    """(distance, volume) tolerance of a comparison with the owner STL, from its mesh: the largest chord sagitta of
    the chassis holes, and the area that the hole polygons lose against the true circles."""
    r = a.hole_d / 2
    sag, vol = 0.0, 0.0
    for sx in (1, -1):
        v = ref.vertices
        dx, dz = v[:, 0] - sx * a.hole_x, v[:, 2] - a.hole_z
        on = np.abs(np.hypot(dx, dz) - r) < 0.05
        if on.sum() < 3:
            raise ValueError(f"owner STL: no hole at x = {sx * a.hole_x}")
        ang = np.unique(np.round(np.arctan2(dz[on], dx[on]), 6))
        gaps = np.diff(np.concatenate([ang, [ang[0] + 2 * math.pi]]))
        g = float(gaps.max())
        n = 2 * math.pi / float(gaps.mean())
        sag = max(sag, r * (1 - math.cos(g / 2)))
        length = float(np.ptp(v[on, 1]))
        vol += (math.pi * r * r - 0.5 * n * r * r * math.sin(2 * math.pi / n)) * length
    return sag + 2 * MODEL_MESH_TOL, vol + 0.01


def compare_with_stl(local: Shape, ref: trimesh.Trimesh, tol_d: float, tol_v: float) -> list[str]:
    """Differences between a solid (STL frame) and the reference mesh: box, volume, surface distance both ways."""
    m = meshdist.mesh(local, MODEL_MESH_TOL)
    out = []
    if np.abs(m.bounds - ref.bounds).max() > tol_d:
        out.append(f"box {m.bounds.round(3).tolist()} != STL {ref.bounds.round(3).tolist()}")
    if abs(m.volume - ref.volume) > tol_v:
        out.append(f"volume {m.volume:.2f} != STL {ref.volume:.2f} mm3 (tolerance {tol_v:.2f})")
    d_ms = meshdist.max_distance(meshdist.surface_points(m), ref)
    d_sm = meshdist.max_distance(meshdist.surface_points(ref), m)
    for what, d in (("model to STL", d_ms), ("STL to model", d_sm)):
        if d > tol_d:
            out.append(f"surface distance {what} {d:.3f} mm > {tol_d:.3f} mm")
    return out


def _slab(z0: float, z1: float) -> Shape:
    """A large box between two heights (STL frame of an anchor)."""
    return Pos(0, 0, (z0 + z1) / 2) * Box(1000, 1000, z1 - z0)


def _ahead(y0: float) -> Shape:
    """A large box past the chassis face of an anchor (STL frame: y > y0)."""
    return Pos(0, y0 + 500, 0) * Box(1000, 1000, 1000)


def remove_seat(local: Shape, chassis, seat_allowed: bool) -> tuple[Shape, list[str]]:
    """Cut off the parts of an anchor (STL frame) that the owner anchor does not have: the shelf extension past the
    chassis face (y > 0) and the seat parts above the shelf top (z > 0). The extension must stay in the shelf band
    (no -Z growth). Only the anchor of the rangefinder seat may carry parts above its shelf top."""
    msgs = []
    low = checks.overlap(local, Pos(0, 500, -chassis.anchor.shelf_t - 500) * Box(1000, 1000, 1000))
    if low > checks.VOL_TOL:
        msgs.append(f"{low:.2f} mm3 of the shelf extension below the shelf (the chassis is there)")
    half = chassis.anchor.shelf_x / 2  # the extension keeps the shelf width (STL x = car y)
    wide = sum(checks._volume(box_cut(local, x=xs, y=(0.0, BIG))) for xs in ((half, BIG), (-BIG, -half)))
    if wide > checks.VOL_TOL:
        msgs.append(f"{wide:.2f} mm3 of the shelf extension outside the shelf width {chassis.anchor.shelf_x}")
    above = checks.overlap(local, _slab(0, 1000))
    if above > checks.VOL_TOL and not seat_allowed:
        msgs.append(
            f"{above:.2f} mm3 above the shelf top (only the anchor of the rangefinder seat may have parts there)"
        )
    if max(low, above, checks.overlap(local, _ahead(0.0))) <= checks.VOL_TOL:
        return local, msgs  # nothing to cut: the plain anchor
    rest = as_shape(local - _ahead(0.0) - _slab(0, 1000))
    return (rest if rest is not None else local), msgs


def remove_extension(local: Shape, chassis) -> tuple[Shape, list[str]]:
    """An extended anchor (STL frame) back to the owner shape: cut out the band that raises the shelf and the band
    that lengthens the legs, and close the gaps. Each band must equal the two leg boxes of the owner geometry, nothing
    may sit below the extended legs, and the shelf part, the bands and the leg part must hold the whole volume.
    Returns the owner shape and the differences."""
    o, raise_, extra = chassis.owner_anchor, chassis.shelf_raise, chassis.leg_extra
    if raise_ <= 0 and extra <= 0:
        return local, []
    msgs = []
    top = -o.shelf_t
    leg_len = o.depth - o.shelf_t
    bottom = top - raise_ - leg_len  # bottom of the owner leg part in the extended anchor
    bands = []
    if raise_ > 0:
        bands.append(("shelf raise", top - raise_, top))
    if extra > 0:
        bands.append(("leg extension", bottom - extra, bottom))
    for what, z0, z1 in bands:
        legs = None
        for sx in (1, -1):
            box = Pos(sx * (o.leg_x0 + o.leg_x1) / 2, -o.leg_t / 2, (z0 + z1) / 2) * Box(
                o.leg_x1 - o.leg_x0, o.leg_t, z1 - z0
            )
            legs = box if legs is None else legs + box
        piece = as_shape(local.intersect(_slab(z0, z1)))
        got = checks._volume(piece)
        same = checks.overlap(piece, legs) if piece is not None else 0.0
        if abs(got - legs.volume) > 1e-3 or abs(same - legs.volume) > 1e-3:
            msgs.append(
                f"{what} band {got:.2f} mm3 ({same:.2f} inside the legs), need the two leg boxes ({legs.volume:.2f} mm3)"
            )
    below = checks.overlap(local, _slab(-1000, bottom - extra))
    if below > checks.VOL_TOL:
        msgs.append(f"{below:.2f} mm3 below the extended legs")
    upper = as_shape(local.intersect(_slab(top, 1000)))
    lower = as_shape(local.intersect(_slab(bottom, top - raise_)))
    if upper is None or lower is None:
        return local, [*msgs, "anchor has no shelf or no legs"]
    return upper + Pos(0, 0, raise_) * lower, msgs


def anchor_findings(asm, chassis, cfg, stud_d: float) -> list[checks.Finding]:
    parts = by_label(asm)
    a = chassis.anchor
    ref = trimesh.load(str(params.repo_path(a.stl)), force="mesh")
    tol_d, tol_v = stl_tolerance(ref, chassis.owner_anchor)
    out = []
    for name, end in anchor_part.ends(cfg).items():
        label = f"anchor_{name}"
        if label not in parts:
            out.append(_err("MECH-ANCHOR", label, "missing part"))
            continue
        part = parts[label]
        local = anchor_part.pose(chassis, end).inverse() * part
        for c in anchor_part.stud_cutters(a, anchor_part.studs_stl(cfg, chassis, end), stud_d + 0.1):
            local = local + c  # fill the approved stud holes
        local, seat_msgs = remove_seat(local, chassis, name == cfg.get("rf_end"))
        local, band_msgs = remove_extension(local, chassis)
        out += [_err("MECH-ANCHOR", label, m) for m in seat_msgs + band_msgs]
        out += [_err("MECH-ANCHOR", label, m) for m in compare_with_stl(local, ref, tol_d, tol_v)]
        out += _anchor_holes(label, part, chassis, stud_d)
    if not out and len(anchor_part.ends(cfg)) == 2:
        out += _pair(parts, chassis)
    return out


def _anchor_holes(label, part, chassis, stud_d) -> list[checks.Finding]:
    """The chassis holes: diameter, distance, height below the shelf top. The stud holes: two, diameter stud_d.
    Holes in the shelf extension past the chassis face (the rangefinder latch bolts) are for MECH-LATCH."""
    a = chassis.anchor
    face = chassis.span / 2
    hs = [h for h in checks.holes(part) if abs(h.x - chassis.center_x) <= face + NUM_TOL]
    ch = [h for h in hs if abs(h.diameter - a.hole_d) <= NUM_TOL]
    st = [h for h in hs if abs(h.diameter - stud_d) <= NUM_TOL]
    out = []
    if len(ch) != 2 or len(st) != 2 or len(hs) != 4:
        d = sorted(round(h.diameter, 3) for h in hs)
        return [_err("MECH-ANCHOR", label, f"holes {d}: need 2 x {a.hole_d} and 2 x {stud_d:.3f}")]
    gap = math.dist((ch[0].x, ch[0].y), (ch[1].x, ch[1].y))
    if abs(gap - 2 * a.hole_x) > NUM_TOL:
        out.append(_err("MECH-ANCHOR", label, f"chassis holes {gap:.3f} mm apart, need {2 * a.hole_x}"))
    for h in ch:
        if abs(h.z - (chassis.shelf_top_z + a.hole_z)) > NUM_TOL:
            out.append(_err("MECH-ANCHOR", label, f"chassis hole z {h.z:.3f}, need {chassis.shelf_top_z + a.hole_z}"))
    return out


def _legs_box(part, chassis):
    """Box of the material below the shelf (the legs): their outer faces are the chassis faces, also when the shelf
    goes on past them (rangefinder seat)."""
    legs = box_cut(part, z=(-BIG, chassis.shelf_top_z - chassis.anchor.shelf_t))
    return (legs if legs is not None else part).bounding_box()


def _pair(parts, chassis) -> list[checks.Finding]:
    f, r = parts["anchor_front"].bounding_box(), parts["anchor_rear"].bounding_box()
    fl, rl = _legs_box(parts["anchor_front"], chassis), _legs_box(parts["anchor_rear"], chassis)
    out = []
    span = fl.max.X - rl.min.X
    if abs(span - chassis.span) > NUM_TOL:
        out.append(_err("MECH-ANCHOR", "anchor pair", f"span {span:.3f} mm, need {chassis.span}"))
    mid = (fl.max.X + rl.min.X) / 2
    if abs(mid - chassis.center_x) > NUM_TOL:
        out.append(_err("MECH-ANCHOR", "anchor pair", f"center x {mid:.3f}, need {chassis.center_x}"))
    for name, b in (("front", f), ("rear", r)):
        if abs(b.max.Y - b.min.Y - chassis.anchor.shelf_x) > NUM_TOL or abs(b.max.Y + b.min.Y) > NUM_TOL:
            out.append(_err("MECH-ANCHOR", f"anchor_{name}", f"width {b.max.Y - b.min.Y:.3f} not centered on y = 0"))
    return out


@REGISTRY.gate("MECH-ANCHOR", roles=("chassis", "lock.deck"), summary="owner anchor pair equals the owner STL")
def _anchor(ctx):
    lk = ctx.component("lock.deck")
    stud_d = lk.clear_d + ctx.facts["print.toml"]["limits"]["hole_comp"]
    return anchor_findings(ctx.asm, ctx.component("chassis"), ctx.cfg, stud_d)


# ---- MECH-LOCK ----------------------------------------------------------------------------------------------------


def wrench_zone(lock, cfg, chassis, x: float, y: float) -> Shape:
    """Room for an open-end wrench on a stud head below the shelf: a disc of the wrench width around the head, and
    a band of the same width from the head to the side of the car (the wrench handle)."""
    z_top = chassis.shelf_top_z - chassis.anchor.shelf_t - lock.head_washer_t
    h = lock.head_k + 2 * cfg["wrench_head_gap"]
    zc = z_top - h / 2
    reach = chassis.anchor.shelf_x / 2 + lock.wrench_w  # past the side of the shelf
    side = 1 if y >= 0 else -1
    zone = Pos(x, y, zc) * Cylinder(lock.wrench_w / 2, h)
    y_end = side * reach
    zone += Pos(x, (y + y_end) / 2, zc) * Box(lock.wrench_w, abs(y_end - y), h)
    return zone


def hand_zone(lock, x: float, y: float, z_deck_top: float) -> Shape:
    """The wing sweep and the finger room around it, from the deck top to the top of the wing nut."""
    h = lock.top_washer_t + lock.wing_h
    return Pos(x, y, z_deck_top + h / 2) * Cylinder(lock.wing_span / 2 + lock.finger_room, h)


def lock_below_shelf(asm, chassis, lock, cfg) -> list[checks.Finding]:
    parts = by_label(asm)
    out = []
    edge = chassis.span / 2
    head_r = max(lock.head_s / math.sqrt(3), lock.head_washer_od / 2)  # hexagon across corners / 2, or the washer
    blockers = [p for lbl, p in parts.items() if lbl.startswith(("ref_chassis_zone", "anchor_"))]
    for x, y in anchor_part.studs_car(cfg):
        where = f"stud ({x:.1f}, {y:.1f})"
        from_edge = edge - abs(x - chassis.center_x)
        if from_edge - head_r <= chassis.free_from_edge + NUM_TOL:
            msg = f"head reaches {from_edge - head_r:.2f} mm from the chassis face, free zone starts at "
            out.append(_err("MECH-LOCK", where, msg + f"{chassis.free_from_edge} mm"))
        zone = wrench_zone(lock, cfg, chassis, x, y)
        for b in blockers:
            v = checks.overlap(zone, b)
            if v > checks.VOL_TOL:
                out.append(_err("MECH-LOCK", where, f"no wrench room: {v:.2f} mm3 in {b.label}"))
    return out


def local_voids(prism, deck, around: Shape, margin: float) -> list[Shape]:
    """The voids of the deck (outline prism minus deck) in the bounding box of `around`, grown by margin. A small box
    keeps the boolean fast on a deck with engraved text."""
    b = around.bounding_box()
    box = Pos(b.center().X, b.center().Y, b.center().Z) * Box(
        b.size.X + 2 * margin, b.size.Y + 2 * margin, b.size.Z + 2 * margin
    )
    p, d = as_shape(prism.intersect(box)), as_shape(deck.intersect(box))
    if p is None:
        return []
    rest = p if d is None else p - d
    return list(rest.solids())


def deck_top_face(deck) -> Face:
    """The plate top: the largest face that points up (standoffs and bosses have smaller tops)."""
    up = [f for f in deck.faces().filter_by(Axis.Z) if f.normal_at().Z > 0]
    return max(up, key=lambda f: f.area)


def _wall_above_pocket(deck, x: float, y: float, hole: float, z_bottom: float) -> float:
    """Material above the pocket, measured on a vertical line just outside the stud hole. Without a pocket the line
    starts at the deck bottom (the gap check finds a missing pocket)."""
    probe = Pos(x, y + hole / 2 + 0.6, z_bottom + 50) * Cylinder(0.05, 100)  # across the slot (slots run along x)
    piece = as_shape(deck.intersect(probe))
    if piece is None:
        return 0.0
    bb = piece.bounding_box()
    return bb.max.Z - bb.min.Z


def lock_on_deck(asm, chassis, lock, cfg, print_cfg) -> list[checks.Finding]:
    """Bolt length, pocket and hole gaps, wall above the pocket, washer on the deck, wing sweep and finger room."""
    parts = by_label(asm)
    if "deck" not in parts:
        return [_err("MECH-LOCK", "deck", "missing part")]
    deck = parts["deck"]
    out = []
    grip = lock.head_washer_t + chassis.anchor.shelf_t + cfg["deck_t"] + lock.top_washer_t
    if lock.length(grip) is None:
        msg = f"no store length for grip {grip:.2f} mm: need {lock.min_length(grip):.2f}, longest {max(lock.lengths)}"
        out.append(_err("MECH-LOCK", "bolt", msg))
    top_face = deck_top_face(deck)
    top = top_face.center().Z
    z_deck_top = chassis.shelf_top_z + cfg["deck_t"]
    if abs(top - z_deck_top) > NUM_TOL:
        out.append(_err("MECH-LOCK", "deck", f"top z {top:.3f}, need {z_deck_top:.3f} (deck_t on the shelf)"))
    min_wall = print_cfg["limits"]["min_wall"]
    margin = chassis.washer_margin
    play = (lock.top_washer_id - lock.thread_d) / 2
    hole = lock.clear_d + print_cfg["limits"]["hole_comp"]
    filled = Face(top_face.outer_wire())
    others = {lbl: p for lbl, p in parts.items() if lbl != "deck"}
    for x, y in anchor_part.studs_car(cfg):
        c = anchor_part.corner(x, y)
        where = f"stud {c} ({x:.1f}, {y:.1f})"
        stud = parts.get(f"ref_stud_{c}")
        if stud is None:
            out.append(_err("MECH-LOCK", where, "missing stud"))
            continue
        need_top = z_deck_top + lock.top_washer_t + lock.wing_m + 2 * lock.pitch
        if stud.bounding_box().max.Z < need_top - NUM_TOL:
            msg = f"bolt end z {stud.bounding_box().max.Z:.2f} below the full wing nut thread {need_top:.2f}"
            out.append(_err("MECH-LOCK", where, msg))
        gap = deck.distance_to(stud)
        if gap < cfg["lock_min_gap"] - NUM_TOL:
            out.append(_err("MECH-LOCK", where, f"deck to stud gap {gap:.3f} < {cfg['lock_min_gap']} mm"))
        wall = _wall_above_pocket(deck, x, y, hole, chassis.shelf_top_z)
        if wall < min_wall - NUM_TOL:
            out.append(_err("MECH-LOCK", where, f"wall above the pocket {wall:.2f} < {min_wall} mm"))
        zt = top_face.center().Z
        disc = (Pos(x, y, zt + 0.5) * Cylinder(lock.top_washer_od / 2 + play + margin, 1)).faces().sort_by(Axis.Z)[0]
        if abs(_area(disc.intersect(filled)) - disc.area) > 1e-3:
            out.append(_err("MECH-LOCK", where, f"top washer with its {margin} mm margin is over an edge of the deck"))
        # the top washer can sit off center by its play on the bolt: the worst side bears on a ring that ends at
        # r_out - play, and its edge reaches r_out + play
        r_out = lock.top_washer_od / 2 - play
        r_in = r_out - cfg["washer_bearing_min"]
        ring = (Pos(x, y, zt + 0.5) * (Cylinder(r_out, 1) - Cylinder(r_in, 1))).faces().sort_by(Axis.Z)[0]
        if abs(_area(ring.intersect(top_face)) - ring.area) > 1e-3:
            msg = f"washer ring of {cfg['washer_bearing_min']} mm is not fully on the deck (hole or slot under it)"
            out.append(_err("MECH-LOCK", where, msg))
        column = Pos(x, y, zt - cfg["deck_t"] / 2) * (Cylinder(r_out, cfg["deck_t"]) - Cylinder(r_in, cfg["deck_t"]))
        solid = checks.overlap(column, deck)
        if solid < column.volume - checks.VOL_TOL:
            msg = f"washer ring is not on solid material through the deck ({column.volume - solid:.1f} mm3 open)"
            out.append(_err("MECH-LOCK", where, msg))
        zone = hand_zone(lock, x, y, z_deck_top)
        for lbl, p in others.items():
            if lbl in (f"ref_stud_{c}", f"ref_wing_{c}"):
                continue
            v = checks.overlap(zone, p)
            if v > checks.VOL_TOL:
                out.append(_err("MECH-LOCK", where, f"wing nut or finger room blocked: {v:.2f} mm3 of {lbl}"))
    return out


def _face_holds(face: Face, disc: Face) -> bool:
    """The disc lies fully on the face (holes in the face filled: a washer bridges its own bolt hole)."""
    return abs(_area(disc.intersect(Face(face.outer_wire()))) - disc.area) <= 1e-3


def _plane_face(shape: Shape, normal: tuple, point: tuple) -> Face | None:
    """The planar face of a shape with this outward normal whose plane contains the point and whose box holds it."""
    for f in shape.faces():
        n = f.normal_at()
        if any(abs(c - want) > 1e-6 for c, want in zip((n.X, n.Y, n.Z), normal, strict=True)):
            continue
        b = f.bounding_box()
        lo, hi = (b.min.X, b.min.Y, b.min.Z), (b.max.X, b.max.Y, b.max.Z)
        if all(lo[i] - NUM_TOL <= point[i] <= hi[i] + NUM_TOL for i in range(3)):
            return f
    return None


def _disc(center: tuple, normal: tuple, r: float) -> Face:
    """A disc face of radius r in the plane through center with this normal."""
    return Face(Wire.make_circle(r, Plane(origin=center, z_dir=normal)))


def washer_fits(asm, chassis, lock, cfg) -> list[checks.Finding]:
    """Radial room of the washers on the anchors, with the washer margin: the stud head washer on the shelf underside,
    and the washer of each anchor-to-chassis bolt on the inner face of its leg (STL frame of the anchor)."""
    parts = by_label(asm)
    a, m = chassis.anchor, chassis.washer_margin
    out = []
    for name, end in anchor_part.ends(cfg).items():
        part = parts.get(f"anchor_{name}")
        if part is None:
            continue
        local = anchor_part.pose(chassis, end).inverse() * part
        for sx in (1, -1):
            point = (sx * a.hole_x, -a.leg_t, a.hole_z)
            face = _plane_face(local, (0, -1, 0), point)
            disc = _disc(point, (0, -1, 0), chassis.bolt_washer_od / 2 + m)
            if face is None or not _face_holds(face, disc):
                msg = f"chassis bolt washer (OD {chassis.bolt_washer_od}) with its {m} mm margin is not on the leg face"
                out.append(_err("MECH-LOCK", f"anchor_{name} bolt x {point[0]:+.0f}", msg))
        for x, y in anchor_part.studs_stl(cfg, chassis, end):
            point = (x, y, -a.shelf_t)
            face = _plane_face(local, (0, 0, -1), point)
            disc = _disc(point, (0, 0, -1), lock.head_washer_od / 2 + m)
            if face is None or not _face_holds(face, disc):
                msg = f"head washer (OD {lock.head_washer_od}) with its {m} mm margin is not on the shelf underside"
                out.append(_err("MECH-LOCK", f"anchor_{name} stud ({x:.1f}, {y:.1f})", msg))
    return out


@REGISTRY.gate("MECH-LOCK", roles=("chassis", "lock.deck"), summary="stud, wrench room, wing nut and fingers")
def _lock(ctx):
    ch, lk = ctx.component("chassis"), ctx.component("lock.deck")
    out = lock_below_shelf(ctx.asm, ch, lk, ctx.cfg) + washer_fits(ctx.asm, ch, lk, ctx.cfg)
    if "deck" in by_label(ctx.asm):
        out += lock_on_deck(ctx.asm, ch, lk, ctx.cfg, ctx.facts["print.toml"])
    return out


# ---- MECH-MATE ----------------------------------------------------------------------------------------------------


def mate(asm, chassis, lock, cfg, print_cfg) -> list[checks.Finding]:
    """Each stud axis goes through a shelf hole and a deck hole (or slot) of the fastener clearance size. The deck
    bottom rests on each shelf top."""
    parts = by_label(asm)
    d = lock.clear_d + print_cfg["limits"]["hole_comp"]
    deck = parts.get("deck")
    out = []
    if deck is None:
        return [_err("MECH-MATE", "deck", "missing part")]
    z0 = chassis.shelf_top_z
    if abs(deck.bounding_box().min.Z - z0) > NUM_TOL:
        out.append(_err("MECH-MATE", "deck", f"bottom z {deck.bounding_box().min.Z:.3f}, shelf top {z0:.3f}"))
    d_holes = vertical_holes(deck)
    for name, end in anchor_part.ends(cfg).items():
        a = parts.get(f"anchor_{name}")
        if a is None:
            out.append(_err("MECH-MATE", f"anchor_{name}", "missing part"))
            continue
        if deck.distance_to(a) > NUM_TOL:
            out.append(
                _err("MECH-MATE", f"anchor_{name}", f"deck does not touch the shelf ({deck.distance_to(a):.3f})")
            )
        a_holes = vertical_holes(a)
        for x, y in anchor_part.studs_car(cfg):
            if x * end <= 0:
                continue
            where = f"stud ({x:.1f}, {y:.1f})"
            if not any(math.dist((h.x, h.y), (x, y)) <= NUM_TOL and abs(h.diameter - d) <= NUM_TOL for h in a_holes):
                out.append(_err("MECH-MATE", where, f"no shelf hole d {d:.3f} on the stud axis"))
            play = 0.0 if x > 0 else cfg["span_tol"]
            if play == 0.0:
                if not any(
                    math.dist((h.x, h.y), (x, y)) <= NUM_TOL and abs(h.diameter - d) <= NUM_TOL for h in d_holes
                ):
                    out.append(_err("MECH-MATE", where, f"no deck hole d {d:.3f} on the stud axis"))
            else:
                z1 = z0 + cfg["deck_t"]
                for dx in (-play, 0.0, play):
                    inner = Pos(x + dx, y, (z0 + z1) / 2) * Cylinder(d / 2 - 0.05, z1 - z0)
                    v = checks.overlap(deck, inner)
                    if v > checks.VOL_TOL:
                        msg = f"slot narrower than the clearance d {d:.3f} at dx {dx:+.2f} ({v:.3f} mm3)"
                        out.append(_err("MECH-MATE", where, msg))
                probe = Pos(x, y, (z0 + z1) / 2) * Cylinder(d / 2 + 0.05, z1 - z0)
                if checks.overlap(deck, probe) <= checks.VOL_TOL:
                    out.append(_err("MECH-MATE", where, f"slot wider than the clearance d {d:.3f}"))
    return out


@REGISTRY.gate("MECH-MATE", roles=("chassis", "lock.deck"), summary="stud axes through shelf and deck, faces touch")
def _mate(ctx):
    return mate(ctx.asm, ctx.component("chassis"), ctx.component("lock.deck"), ctx.cfg, ctx.facts["print.toml"])


# ---- MECH-CONT ----------------------------------------------------------------------------------------------------

CARRIED = ("deck", "ref_pcb", "ref_pi", "ref_lidar")  # parts that the deck carries (each needs a load path)
MOVING = (*CARRIED, "ref_screw")  # parts that come off with the deck


def continuity(asm, cfg) -> list[checks.Finding]:
    """Each printed part is one solid. Each payload part has a path of touching parts to a chassis zone."""
    parts = by_label(asm)
    out = []
    for lbl, p in parts.items():
        if not lbl.startswith("ref_") and len(p.solids()) != 1:
            out.append(_err("MECH-CONT", lbl, f"{len(p.solids())} solids, need 1"))
    labels = list(parts)
    adj = {lbl: set() for lbl in labels}
    for i, a in enumerate(labels):
        for b in labels[i + 1 :]:
            if checks._bbox_gap(parts[a].bounding_box(), parts[b].bounding_box()) > NUM_TOL:
                continue
            if parts[a].distance_to(parts[b]) <= NUM_TOL:
                adj[a].add(b)
                adj[b].add(a)
    ground = {lbl for lbl in labels if lbl.startswith("ref_chassis_zone")}
    seen, todo = set(ground), deque(ground)
    while todo:
        for n in adj[todo.popleft()] - seen:
            seen.add(n)
            todo.append(n)
    for lbl in labels:
        if lbl.startswith(CARRIED) and lbl not in seen:
            out.append(_err("MECH-CONT", lbl, "no path of touching parts to the chassis"))
    for name in anchor_part.ends(cfg):
        if "deck" in parts and f"anchor_{name}" not in adj["deck"]:
            out.append(_err("MECH-CONT", "deck", f"does not touch anchor_{name}"))
    return out


@REGISTRY.gate("MECH-CONT", summary="one solid per printed part, a load path from each payload to the chassis")
def _cont(ctx):
    return continuity(ctx.asm, ctx.cfg)


# ---- MECH-PATH ----------------------------------------------------------------------------------------------------

FIXED = (
    "anchor_",
    "ref_stud_",
    "ref_chassis_",
    "latch",
    "ref_latch_bolt_",
    "ref_rangefinder",
)  # label prefixes of the parts that stay on the car when the deck comes off (the latch and the rangefinder too)


def removal_path(asm, cfg, dx_rear: float = 0.0) -> list[checks.Finding]:
    """The deck (with the parts that it carries, wing nuts off) lifts straight up past the stud tops. dx_rear moves
    the rear studs along X (span tolerance)."""
    parts = by_label(asm)
    if "deck" not in parts:
        return [_err("MECH-PATH", "deck", "missing part")]
    moving = [p for lbl, p in parts.items() if lbl.startswith(MOVING)]
    fixed = []
    for lbl, p in parts.items():
        if lbl.startswith(FIXED):
            fixed.append(Pos(dx_rear, 0, 0) * p if (lbl.startswith("ref_stud_r") and dx_rear) else p)
    top = max(p.bounding_box().max.Z for p in fixed)
    lift = top - parts["deck"].bounding_box().min.Z + cfg["path_lift"]
    out = []
    for m in moving:
        for f in fixed:
            fb, mb = f.bounding_box(), m.bounding_box()
            if fb.max.Z <= mb.min.Z - NUM_TOL or checks._bbox_gap(mb, fb) > lift:
                continue
            # the part of m above the footprint of f (smaller booleans)
            cx, cy = (fb.min.X + fb.max.X) / 2, (fb.min.Y + fb.max.Y) / 2
            crop = Pos(cx, cy, (mb.min.Z + mb.max.Z) / 2) * Box(
                fb.max.X - fb.min.X + 2, fb.max.Y - fb.min.Y + 2, mb.max.Z - mb.min.Z + 2
            )
            piece = as_shape(m.intersect(crop))
            if piece is None or checks._volume(piece) <= checks.VOL_TOL:
                continue
            steps = math.ceil((fb.max.Z - mb.min.Z) / cfg["path_step"])
            for i in range(steps + 1):
                v = checks._volume((Pos(0, 0, i * cfg["path_step"]) * piece).intersect(f))
                if v > checks.VOL_TOL:
                    msg = f"hits {f.label} at lift {i * cfg['path_step']:.1f} mm (rear studs dx {dx_rear:+.1f})"
                    out.append(_err("MECH-PATH", m.label, msg))
                    break
    return out


@REGISTRY.gate("MECH-PATH", summary="the deck lifts off the studs, also at the span tolerance")
def _path(ctx):
    tol = ctx.cfg["span_tol"]
    return [f for dx in (0.0, -tol, tol) for f in removal_path(ctx.asm, ctx.cfg, dx)]


# ---- MECH-MOUNT ---------------------------------------------------------------------------------------------------


def _mount_holes(cfg, comp, print_cfg, hw) -> list[tuple[str, float, float, float]]:
    """(what, x, y, d) of each payload mount hole that the deck must have. Positions: the board files, the lidar
    datasheet and the placement of the design file. Diameters: the insert and pilot facts."""
    f = hw["fasteners"]
    out = []
    for role, key, d in (("board.power", "pcb", f["m3_insert_hole"]), ("board.compute", "pi", f["m25_pilot"])):
        b = comp[role]
        for x, y, _ in payload.mount_points(b, cfg[f"{key}_x"], cfg[f"{key}_y"], cfg[f"{key}_rot"]):
            out.append((b.name, x, y, d))
    lid, sc = comp["sensor.lidar"], comp["screw.lidar"]
    for x, y in payload.lidar_ear_points(lid, cfg["lidar_x"], cfg["lidar_y"], cfg["lidar_yaw"]):
        out.append((lid.name, x, y, sc.insert_d))
    return out


def mounts(asm, cfg, comp, print_cfg, hw) -> list[checks.Finding]:
    """The deck has each mount hole (position, diameter, vertical). The lidar screw engages its insert and stays in
    the deck. The lidar ear holes are on the datasheet spacing."""
    parts = by_label(asm)
    deck = parts.get("deck")
    if deck is None:
        return [_err("MECH-MOUNT", "deck", "missing part")]
    have = vertical_holes(deck)
    out = []
    for what, x, y, d in _mount_holes(cfg, comp, print_cfg, hw):
        if not any(math.dist((h.x, h.y), (x, y)) <= NUM_TOL and abs(h.diameter - d) <= NUM_TOL for h in have):
            out.append(_err("MECH-MOUNT", f"{what} ({x:.2f}, {y:.2f})", f"no deck hole d {d:.3f}"))
    out += _standoff_heights(deck, cfg, comp)
    lid, sc = comp["sensor.lidar"], comp["screw.lidar"]
    length = payload.lidar_screw_length(sc, lid, cfg)
    if length is None:
        out.append(_err("MECH-MOUNT", "screw.lidar", "no store length engages the insert and stays in the deck"))
    return out


def _standoff_heights(deck, cfg, comp) -> list[checks.Finding]:
    """Measured on the deck: each board standoff rises at least standoff_min above the deck top (the rev3 board has
    bare copper with VBAT_RAW on its underside)."""
    z_top = deck_top_face(deck).center().Z
    out = []
    for role, key in (("board.power", "pcb"), ("board.compute", "pi")):
        b = comp[role]
        if not b.standoff_min:
            continue
        od = cfg[f"{key}_standoff_od"]
        for x, y, d in payload.mount_points(b, cfg[f"{key}_x"], cfg[f"{key}_y"], cfg[f"{key}_rot"]):
            px = x + (d / 2 + od / 2) / 2  # in the standoff wall, beside the hole
            probe = Pos(px, y, z_top + 50) * Cylinder(0.05, 100)
            piece = as_shape(deck.intersect(probe))
            h = (piece.bounding_box().max.Z - z_top) if piece is not None else 0.0
            if h < b.standoff_min - NUM_TOL:
                msg = f"standoff {h:.2f} mm above the deck < {b.standoff_min} mm"
                out.append(_err("MECH-MOUNT", f"{b.name} ({x:.1f}, {y:.1f})", msg))
    return out


@REGISTRY.gate(
    "MECH-MOUNT",
    roles=("board.power", "board.compute", "sensor.lidar", "screw.lidar"),
    summary="the deck has each payload mount hole",
)
def _mount(ctx):
    return mounts(ctx.asm, ctx.cfg, ctx.components, ctx.facts["print.toml"], ctx.facts["hardware.toml"])


# ---- MECH-FOV -----------------------------------------------------------------------------------------------------

OWN = ("ref_lidar", "ref_screw_lidar")  # the lidar and its screws


def fov(asm, lidar, chassis, cfg) -> list[checks.Finding]:
    """The lidar sits on the deck top. No other part reaches the optical band (window_z0 above the seat, all round).
    The lidar is the highest part."""
    parts = by_label(asm)
    lid = parts.get("ref_lidar")
    if lid is None:
        return [_err("MECH-FOV", "ref_lidar", "missing part")]
    seat = lid.bounding_box().min.Z
    z_deck_top = chassis.shelf_top_z + cfg["deck_t"]
    out = []
    if abs(seat - z_deck_top) > NUM_TOL:
        out.append(_err("MECH-FOV", "ref_lidar", f"seat z {seat:.3f}, need the deck top {z_deck_top:.3f}"))
    # owner: the lidar cables point to the center of the car. ports_side -1: the ports are right of the arrow
    a = math.radians(cfg["lidar_yaw"] + 90 * lidar.ports_side)
    to_center = (chassis.center_x - cfg["lidar_x"], -cfg["lidar_y"])
    if math.cos(a) * to_center[0] + math.sin(a) * to_center[1] <= 0:
        out.append(_err("MECH-FOV", "ref_lidar", "the lidar ports point away from the car center"))
    band = seat + lidar.window_z0
    top = lid.bounding_box().max.Z
    for lbl, p in parts.items():
        if lbl.startswith(OWN):
            continue
        z = p.bounding_box().max.Z
        if z > band + NUM_TOL:
            out.append(_err("MECH-FOV", lbl, f"top z {z:.2f} reaches the optical band from {band:.2f}"))
        if z >= top - NUM_TOL:
            out.append(_err("MECH-FOV", lbl, f"top z {z:.2f} not below the lidar top {top:.2f}"))
    return out


@REGISTRY.gate("MECH-FOV", roles=("sensor.lidar", "chassis"), summary="optical band free, lidar highest and lowest")
def _fov(ctx):
    return fov(ctx.asm, ctx.component("sensor.lidar"), ctx.component("chassis"), ctx.cfg)


# ---- MECH-CABLE ---------------------------------------------------------------------------------------------------

STAY = ("deck",)  # the deck is checked by the plug sweep; every other part blocks the plug column


def plug_box(
    plug, along: str, clearance: float, x: float, y: float, zc: float, length: float, grow: float = 0.0
) -> Shape:
    """The plug section plus its clearance on each side (and grow), length along z, centered at zc."""
    w, t = plug.width + 2 * clearance + grow, plug.thickness + 2 * clearance + grow
    sx, sy = (w, t) if along == "x" else (t, w)
    return Pos(x, y, zc) * Box(sx, sy, length)


def cable(asm, cfg, comp, chassis, print_cfg) -> list[checks.Finding]:
    """Each plug of the design file goes through its hole: the plug section with its clearance moves straight down
    from above the deck to below it and meets no material. Above and below the deck its column is free of other
    parts. Each hole is at least cable_edge_min from the deck edge and min_wall from other holes. The plug zone at
    the lidar ports is free."""
    parts = by_label(asm)
    deck = parts.get("deck")
    if deck is None:
        return [_err("MECH-CABLE", "deck", "missing part")]
    z0 = chassis.shelf_top_z
    z1 = z0 + cfg["deck_t"]
    ln = cfg["cable_plug_len"]
    filled = Face(deck_top_face(deck).outer_wire())
    others = {lbl: p for lbl, p in parts.items() if not lbl.startswith(STAY)}
    out, unmeasured = [], []
    for h in cfg["cable_holes"]:
        where = f"{h['name']} ({h['x']:.1f}, {h['y']:.1f})"
        plug = comp[h["connector"]]
        if any(v is None for v in (plug.width, plug.thickness)):
            unmeasured.append(f"{h['name']}: {plug.name} plug size")
            continue
        # the printed slot is hole_comp smaller than the CAD slot: the CAD slot must take the plug, the clearance
        # and hole_comp (0.01 mm less, so that equal faces do not count as an overlap)
        grow = print_cfg["limits"]["hole_comp"] - 0.01
        box = plug_box(plug, h["along"], cfg["cable_clearance"], h["x"], h["y"], 0, cfg["deck_t"], grow)
        for dz in (z0 - cfg["deck_t"] / 2, (z0 + z1) / 2, z1 + cfg["deck_t"] / 2):
            v = checks.overlap(deck, Pos(0, 0, dz) * box)
            if v > checks.VOL_TOL:
                out.append(_err("MECH-CABLE", where, f"{plug.name} with clearance meets the deck ({v:.2f} mm3)"))
                break
        column = plug_box(
            plug, h["along"], cfg["cable_clearance"], h["x"], h["y"], z0 + cfg["deck_t"] / 2, 2 * ln + cfg["deck_t"]
        )
        for lbl, p in others.items():
            if checks.overlap(column, p) > checks.VOL_TOL:
                out.append(_err("MECH-CABLE", where, f"plug path blocked by {lbl}"))
    out += _hole_voids(deck, cfg, filled, z0, z1)
    if unmeasured and not any(f.severity == "error" for f in out):
        raise NotChecked("; ".join(unmeasured))
    out += _lidar_plug_zone(parts, cfg, comp, chassis)
    return out


def _hole_voids(deck, cfg, filled, z0: float, z1: float) -> list[checks.Finding]:
    """Measured on the deck: the void of each cable hole (the deck outline minus the deck) is at least
    cable_edge_min from the deck edge and cable_web_min from every other void (other holes, slots, pockets)."""
    prism = extrude(filled, amount=z1 - z0, dir=(0, 0, -1))
    edge_wire = filled.outer_wire()
    out = []
    for h in cfg["cable_holes"]:
        where = f"{h['name']} ({h['x']:.1f}, {h['y']:.1f})"
        probe = Pos(h["x"], h["y"], (z0 + z1) / 2) * Box(1, 1, z1 - z0)
        first = [v for v in local_voids(prism, deck, probe, 40.0) if v.is_inside(Vector(h["x"], h["y"], (z0 + z1) / 2))]
        if len(first) != 1:
            out.append(_err("MECH-CABLE", where, f"{len(first)} holes at the hole position, need 1"))
            continue
        voids = local_voids(prism, deck, first[0], cfg["cable_web_min"] + 1.0)
        mine = [v for v in voids if v.is_inside(Vector(h["x"], h["y"], (z0 + z1) / 2))]
        if len(mine) != 1:
            out.append(_err("MECH-CABLE", where, f"{len(mine)} holes at the hole position, need 1"))
            continue
        v = mine[0]
        zc = (z0 + z1) / 2
        merged = [o["name"] for o in cfg["cable_holes"] if o is not h and v.is_inside(Vector(o["x"], o["y"], zc))]
        if merged:
            out.append(_err("MECH-CABLE", where, f"web 0 mm: the hole runs into {merged[0]}"))
        edge = v.distance_to(edge_wire)
        if edge < cfg["cable_edge_min"] - NUM_TOL:
            out.append(_err("MECH-CABLE", where, f"{edge:.1f} mm from the deck edge, need {cfg['cable_edge_min']}"))
        for o in voids:
            if o is v or checks._bbox_gap(o.bounding_box(), v.bounding_box()) >= cfg["cable_web_min"]:
                continue
            d = v.distance_to(o)
            if d < cfg["cable_web_min"] - NUM_TOL:
                c = o.bounding_box().center()
                msg = f"web {d:.2f} mm to the hole at ({c.X:.1f}, {c.Y:.1f}), need {cfg['cable_web_min']}"
                out.append(_err("MECH-CABLE", where, msg))
    return out


def _lidar_plug_zone(parts, cfg, comp, chassis) -> list[checks.Finding]:
    """Room for the plugs at the lidar port side: a box of cable_plug_len out from the port face, as wide as the
    body, from the seat up to the optical band."""
    lid = comp.get("sensor.lidar")
    if lid is None or "ref_lidar" not in parts:
        return []
    z_seat = chassis.shelf_top_z + cfg["deck_t"]
    # ports_side -1: the ports are right of the arrow (arrow yaw - 90)
    a = math.radians(cfg["lidar_yaw"] + 90 * lid.ports_side)
    d = lid.body / 2 + cfg["cable_plug_len"] / 2
    cx, cy = cfg["lidar_x"] + d * math.cos(a), cfg["lidar_y"] + d * math.sin(a)
    zone = (
        Pos(cx, cy, z_seat + lid.window_z0 / 2)
        * Rot(0, 0, math.degrees(a))
        * Box(cfg["cable_plug_len"], lid.body, lid.window_z0)
    )
    out = []
    for lbl, p in parts.items():
        if lbl.startswith((*OWN, "deck")):
            continue
        v = checks.overlap(zone, p)
        if v > checks.VOL_TOL:
            out.append(_err("MECH-CABLE", "lidar ports", f"plug zone blocked by {lbl} ({v:.2f} mm3)"))
    return out


@REGISTRY.gate(
    "MECH-CABLE",
    roles=("connector.cable", "connector.usb_eth", "chassis", "sensor.lidar"),
    summary="each plug goes through its hole, holes away from edges and each other, lidar plugs have room",
)
def _cable(ctx):
    return cable(ctx.asm, ctx.cfg, ctx.components, ctx.component("chassis"), ctx.facts["print.toml"])


# ---- MECH-TEXT ----------------------------------------------------------------------------------------------------

LABEL_RE = re.compile(r"^(M[\d.]+) (CLR|INS|PIL) Ø([\d.]+)$")


def _label_holes(group, cfg, comp, hw, print_cfg) -> tuple[str, str, float, list[tuple[float, float]]]:
    """(thread, kind, nominal diameter, hole points) of a label group, from the facts and the placement. The nominal
    diameter of a clearance hole is the CAD diameter minus hole_comp."""
    f, hc = hw["fasteners"], print_cfg["limits"]["hole_comp"]
    if group == "stud":
        lk = comp["lock.deck"]
        # one group: the four studs (one fastener). The size is measured on the round front holes. MECH-MATE checks
        # that the rear slots have the same width
        pts = [(x, y) for x, y in anchor_part.studs_car(cfg) if x > 0]
        return lk.thread.split("-")[0], "CLR", lk.clear_d + hc, pts
    if group == "pcb":
        b = comp["board.power"]
        pts = [(x, y) for x, y, _ in payload.mount_points(b, cfg["pcb_x"], cfg["pcb_y"], cfg["pcb_rot"])]
        return "M3", "INS", f["m3_insert_hole"], pts
    if group == "pi":
        b = comp["board.compute"]
        pts = [(x, y) for x, y, _ in payload.mount_points(b, cfg["pi_x"], cfg["pi_y"], cfg["pi_rot"])]
        return "M2.5", "PIL", f["m25_pilot"], pts
    if group == "lidar":
        lid, sc = comp["sensor.lidar"], comp["screw.lidar"]
        pts = payload.lidar_ear_points(lid, cfg["lidar_x"], cfg["lidar_y"], cfg["lidar_yaw"])
        return f"M{sc.thread_d:g}", "INS", sc.insert_d, pts
    raise KeyError(f"unknown label group {group}")


def text(asm, cfg, comp, chassis, hw, print_cfg) -> list[checks.Finding]:
    """Each hole group has a label. Its thread, kind and diameter equal the holes measured in the deck (minus
    hole_comp for a clearance hole). The engraving is in the deck top, inside the outline, min_wall from every
    hole and pocket, not under a part, and its mean stroke is at least min_text_stroke."""
    parts = by_label(asm)
    deck = parts.get("deck")
    if deck is None:
        return [_err("MECH-TEXT", "deck", "missing part")]
    hc = print_cfg["limits"]["hole_comp"]
    z0 = chassis.shelf_top_z
    z1 = z0 + cfg["deck_t"]
    top = deck_top_face(deck)
    filled = Face(top.outer_wire())
    prism = extrude(filled, amount=z1 - z0, dir=(0, 0, -1))
    others = {lbl: p for lbl, p in parts.items() if lbl != "deck" and not lbl.startswith(("ref_wing", "ref_stud"))}
    out = []
    labels = cfg.get("labels", [])
    for group in LABEL_GROUPS:
        if not any(lb["group"] == group for lb in labels):
            out.append(_err("MECH-TEXT", group, "no label for this hole group"))
    for lb in labels:
        where = f"label '{lb['text']}' ({lb['x']:.1f}, {lb['y']:.1f})"
        m = LABEL_RE.match(" ".join(lb["text"].split()))
        if m is None:
            out.append(_err("MECH-TEXT", where, "text is not '<thread> <CLR|INS|PIL> Ø<diameter>'"))
            continue
        thread, kind, d_cad, pts = _label_holes(lb["group"], cfg, comp, hw, print_cfg)
        out += _label_near_its_group(lb, where, cfg, comp, hw, print_cfg, z1)
        measured = []
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        region = Pos((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, z0 + 19) * Box(
            max(xs) - min(xs) + 12, max(ys) - min(ys) + 12, 40
        )  # the deck and its standoffs around the group
        near = as_shape(deck.intersect(region))
        have = vertical_holes(near)
        for x, y in pts:
            # the smallest hole on the axis (a pocket below a stud hole is coaxial and larger)
            h = sorted((h for h in have if math.dist((h.x, h.y), (x, y)) <= NUM_TOL), key=lambda h: h.diameter)
            if not h:
                out.append(_err("MECH-TEXT", where, f"no {lb['group']} hole at ({x:.2f}, {y:.2f})"))
                continue
            if abs(h[0].diameter - d_cad) > NUM_TOL:
                out.append(_err("MECH-TEXT", where, f"hole d {h[0].diameter:.3f} is not the fact size {d_cad:.3f}"))
            measured.append(h[0].diameter - (hc if kind == "CLR" else 0.0))
        if measured:
            nominal = measured[0]
            if any(abs(v - nominal) > NUM_TOL for v in measured):
                out.append(_err("MECH-TEXT", where, f"the group has holes of different sizes {sorted(set(measured))}"))
            want = f"{thread} {kind} Ø{nominal:.1f}"
            if " ".join(lb["text"].split()) != want or abs(float(m.group(3)) - nominal) > 0.005:
                out.append(_err("MECH-TEXT", where, f"says '{lb['text']}', the holes are '{want}'"))
        faces = label_part.placed(lb, cfg, z1)
        cut = label_part.cutter(lb, cfg, z1)
        # the box around the glyphs stands in for the glyphs in the area checks (conservative, and much faster than
        # booleans with the glyph faces)
        cb = cut.bounding_box()
        rect = Pos(cb.center().X, cb.center().Y, cb.center().Z) * Box(cb.size.X, cb.size.Y, cb.size.Z)
        if abs(checks.overlap(rect, prism) - rect.volume) > 1e-3:
            out.append(_err("MECH-TEXT", where, "text is off the deck"))
            continue
        m_wall = print_cfg["limits"]["min_wall"]
        grow = m_wall + 1.0
        zone = Pos(cb.center().X, cb.center().Y, (z0 + z1) / 2) * Box(
            cb.size.X + 2 * grow, cb.size.Y + 2 * grow, z1 - z0
        )
        local = as_shape(deck.intersect(zone))
        lp = as_shape(prism.intersect(zone))
        voids = list((lp - local).solids()) if local is not None else []
        engraving = [v for v in voids if v.bounding_box().min.Z >= z1 - cfg["label_depth"] - NUM_TOL]
        removed = sum(v.volume for v in engraving if checks._bbox_gap(v.bounding_box(), cb) <= NUM_TOL)
        depth = z1 - min((v.bounding_box().min.Z for v in engraving), default=z1)
        if depth < print_cfg["limits"]["min_text_depth"] - NUM_TOL:
            out.append(
                _err("MECH-TEXT", where, f"engraving {depth:.2f} mm deep < {print_cfg['limits']['min_text_depth']} mm")
            )
        if removed < 0.5 * cut.volume:
            msg = f"not engraved: {removed:.2f} of {cut.volume:.2f} mm3 removed"
            out.append(_err("MECH-TEXT", where, msg))
        for v in voids:
            if any(v is e for e in engraving):
                continue
            vb = v.bounding_box()
            if checks._bbox_gap(vb, cb) <= NUM_TOL and checks.overlap(v, rect) > checks.VOL_TOL:
                out.append(_err("MECH-TEXT", where, "text is over a hole or a pocket"))
                continue
            if checks._bbox_gap(vb, cb) >= m_wall:
                continue
            gap = v.distance_to(rect)
            if gap < m_wall - NUM_TOL:
                c = vb.center()
                out.append(_err("MECH-TEXT", where, f"{gap:.2f} mm from a hole or pocket at ({c.X:.1f}, {c.Y:.1f})"))
        h = cfg["label_view_h"]
        column = Pos(cb.center().X, cb.center().Y, z1 + h / 2) * Box(cb.size.X, cb.size.Y, h)
        for lbl, p in others.items():
            if checks._bbox_gap(column.bounding_box(), p.bounding_box()) > 0:
                continue
            if checks.overlap(column, p) > checks.VOL_TOL:
                out.append(_err("MECH-TEXT", where, f"hidden under {lbl}"))
        s = label_part.stroke(faces)
        if s < print_cfg["limits"]["min_text_stroke"] - NUM_TOL:
            out.append(
                _err("MECH-TEXT", where, f"mean stroke {s:.2f} mm < {print_cfg['limits']['min_text_stroke']} mm")
            )
    return out


LABEL_GROUPS = ("stud", "pcb", "pi", "lidar")


def _group_points(group, cfg, comp, hw, print_cfg) -> list[tuple[float, float]]:
    """All hole points of a group for the distance to its label (the studs: all four, also the rear slots)."""
    if group == "stud":
        return list(anchor_part.studs_car(cfg))
    return list(_label_holes(group, cfg, comp, hw, print_cfg)[3])


def _rect_distance(b, x: float, y: float) -> float:
    """Top-view distance from a point to a bounding box (0 inside)."""
    dx = max(b.min.X - x, 0.0, x - b.max.X)
    dy = max(b.min.Y - y, 0.0, y - b.max.Y)
    return math.hypot(dx, dy)


def _label_near_its_group(lb, where, cfg, comp, hw, print_cfg, z_top) -> list[checks.Finding]:
    """A label is within label_reach of a hole of its own group, and no hole of another group is nearer."""
    b = label_part.cutter(lb, cfg, z_top).bounding_box()
    dist = {
        g: min(_rect_distance(b, x, y) for x, y in _group_points(g, cfg, comp, hw, print_cfg)) for g in LABEL_GROUPS
    }
    own = dist[lb["group"]]
    out = []
    if own > cfg["label_reach"] + NUM_TOL:
        out.append(_err("MECH-TEXT", where, f"{own:.1f} mm from its {lb['group']} holes, limit {cfg['label_reach']}"))
    nearer = [g for g, d in dist.items() if g != lb["group"] and d <= own]
    if nearer:
        out.append(
            _err(
                "MECH-TEXT",
                where,
                f"nearer to the {nearer[0]} holes ({dist[nearer[0]]:.1f} mm) than to its own ({own:.1f} mm)",
            )
        )
    return out


@REGISTRY.gate(
    "MECH-TEXT",
    roles=("lock.deck", "board.power", "board.compute", "sensor.lidar", "screw.lidar", "chassis"),
    summary="each hole group has a readable label with the measured hole size",
)
def _text(ctx):
    hw, pr = ctx.facts["hardware.toml"], ctx.facts["print.toml"]
    return text(ctx.asm, ctx.cfg, ctx.components, ctx.component("chassis"), hw, pr)


# ---- MECH-FOOT ----------------------------------------------------------------------------------------------------


def tyre_boxes(chassis, z0: float, h: float) -> list[tuple[str, Shape]]:
    """Plan-view envelope of each tyre (front: with the steer margin) as a tall box from z0 up by h."""
    out = []
    for (sx, sy), name in anchor_part.CORNERS.items():
        m = chassis.steer_margin if sx > 0 else 0.0
        length, width = chassis.tyre_d + 2 * m, chassis.tyre_w + 2 * m
        x, y = chassis.center_x + chassis.axle_offset_x + sx * chassis.wheelbase / 2, sy * chassis.track / 2
        out.append((f"tyre_{name}", Pos(x, y, z0 + h / 2) * Box(length, width, h)))
    return out


def footprint(asm, chassis, cfg) -> list[checks.Finding]:
    """In the top view: each printed part and each carried part is inside the vehicle footprint (over the tyres),
    clear of the tyre envelopes, and 80 mm wide or less (the shelf width) above the anchors."""
    parts = by_label(asm)
    half_w = chassis.track / 2 + chassis.tyre_w / 2
    half_l = chassis.wheelbase / 2 + chassis.tyre_d / 2
    inner = chassis.span / 2 - chassis.anchor.shelf_y
    out = []
    zb = min(p.bounding_box().min.Z for p in parts.values())
    zt = max(p.bounding_box().max.Z for p in parts.values())
    tyres = tyre_boxes(chassis, zb - 1, zt - zb + 2)
    cx = chassis.center_x + chassis.axle_offset_x  # the wheelbase center
    for lbl, p in parts.items():
        if lbl.startswith("ref_") and not lbl.startswith(MOVING):
            continue  # chassis zones, studs and wing nuts: on the anchors
        b = p.bounding_box()
        if (
            max(abs(b.min.Y), abs(b.max.Y)) > half_w + NUM_TOL
            or max(abs(b.min.X - cx), abs(b.max.X - cx)) > half_l + NUM_TOL
        ):
            out.append(_err("MECH-FOOT", lbl, f"outside the footprint (|y| <= {half_w:.1f}, |x| <= {half_l:.1f})"))
        for name, t in tyres:
            if checks._bbox_gap(b, t.bounding_box()) > 0:
                continue
            v = checks.overlap(p, t)
            if v > checks.VOL_TOL:
                out.append(_err("MECH-FOOT", lbl, f"over the {name} envelope in the top view ({v:.1f} mm3)"))
        for sx in (1, -1):
            zone = Pos(chassis.center_x + sx * (inner + 100), 0, (zb + zt) / 2) * Box(200, 1000, zt - zb + 2)
            piece = as_shape(p.intersect(zone)) if checks._bbox_gap(b, zone.bounding_box()) <= 0 else None
            if piece is None or checks._volume(piece) <= checks.VOL_TOL:
                continue
            pb = piece.bounding_box()
            if pb.max.Y - pb.min.Y > chassis.anchor.shelf_x + NUM_TOL:
                msg = f"{pb.max.Y - pb.min.Y:.1f} mm wide above the {'front' if sx > 0 else 'rear'} anchor"
                out.append(_err("MECH-FOOT", lbl, msg + f", limit {chassis.anchor.shelf_x}"))
    return out


@REGISTRY.gate("MECH-FOOT", roles=("chassis",), summary="inside the footprint, clear of the tyres, narrow over anchors")
def _foot(ctx):
    return footprint(ctx.asm, ctx.component("chassis"), ctx.cfg)


# ---- MECH-RANGE ---------------------------------------------------------------------------------------------------

RANGE_SUFFIX = "_range"


def range_cases(facts: dict, cfg: dict) -> tuple[list[tuple[str, str, str, float]], list[str]]:
    """(cases, missing). A case is (file, table, key, value) at one end of an assumed range. cfg range_checks lists the
    (file, table, key) values that change the fit. An assumed value there without a range is missing."""
    cases, missing = [], []
    for item in cfg["range_checks"]:
        table = facts[item["file"]][item["table"]]
        if table["status"] == "confirmed":
            continue
        rng = table.get(item["key"] + RANGE_SUFFIX)
        if rng is None:
            missing.append(f"{item['file']} [{item['table']}] {item['key']}")
            continue
        lo, hi = rng
        if not lo <= table[item["key"]] <= hi:
            raise ValueError(f"[{item['table']}] {item['key']} = {table[item['key']]} is outside its range {rng}")
        cases += [(item["file"], item["table"], item["key"], lo), (item["file"], item["table"], item["key"], hi)]
    return cases, missing


def with_fact(facts: dict, file: str, table: str, key: str, value) -> dict:
    out = {f: {t: dict(v) for t, v in d.items()} for f, d in facts.items()}
    out[file][table][key] = value
    return out


def range_findings(ctx, cases, registry=None) -> list[checks.Finding]:
    """Rebuild the model at each case (one fact at one end of its range) and run the gates of its range_checks
    item. A gate that does not pass is a finding."""
    from rccar_mech import components, gates, models

    registry = registry or REGISTRY
    mod = models.module(ctx.name)
    items = {(i["file"], i["table"], i["key"]): i for i in ctx.cfg["range_checks"]}
    out = []
    for file, table, key, value in cases:
        facts = with_fact(ctx.facts, file, table, key, value)
        comp = components.COMPONENTS.resolve(ctx.cfg["profile"]["components"], facts)
        asm = mod.build_from(ctx.cfg, facts, comp)
        sub = gates.Context(ctx.name, asm, ctx.cfg, facts, comp, ctx.out_dir)
        for gid in items[(file, table, key)]["gates"]:
            r = gates.run_one(gid, sub, registry)
            if r.state not in ("pass", "not_applicable"):
                first = r.findings[0] if r.findings else None
                detail = f"{first.where}: {first.message}" if first else r.reason
                out.append(_err("MECH-RANGE", f"[{table}] {key} = {value:g}", f"{gid} {r.state}: {detail}"))
    return out


@REGISTRY.gate("MECH-RANGE", summary="the fit gates pass at both ends of each assumed range")
def _range(ctx):
    cases, missing = range_cases(ctx.facts, ctx.cfg)
    out = range_findings(ctx, cases)
    if missing and not out:
        raise NotChecked(f"assumed values without a range: {missing}")
    if missing:
        msg = f"assumed values without a range (the gate is not_checked after the errors): {missing}"
        out.append(checks.Finding("MECH-RANGE", "warning", "range_checks", msg))
    return out
