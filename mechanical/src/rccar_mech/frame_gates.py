"""Gates of the rev3 frame. They read the parts of the assembly by label and the facts of the components.
Expected values come from the facts, the owner STL and the design file, never from the layout code of the model.

Labels: anchor_front, anchor_rear (printed), ref_chassis_zone_front, ref_chassis_zone_rear (chassis and its bolts
and nuts below the shelf), ref_stud_<fl|fr|rl|rr> (one stud: bolt, washers, nuts).
"""

import math

import numpy as np
import trimesh
from build123d import Box, Cylinder, Pos, Shape

from rccar_mech import checks, meshdist, params
from rccar_mech.gates import REGISTRY
from rccar_mech.parts import anchor as anchor_part

MODEL_MESH_TOL = 0.001  # mm: chord tolerance of the model mesh in a comparison with an STL
NUM_TOL = 1e-3  # mm


def _err(gate, where, msg):
    return checks.Finding(gate, "error", where, msg)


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


def anchor_findings(asm, chassis, cfg, stud_d: float) -> list[checks.Finding]:
    parts = by_label(asm)
    a = chassis.anchor
    ref = trimesh.load(str(params.repo_path(a.stl)), force="mesh")
    tol_d, tol_v = stl_tolerance(ref, a)
    out = []
    for name, end in anchor_part.ENDS.items():
        label = f"anchor_{name}"
        if label not in parts:
            out.append(_err("MECH-ANCHOR", label, "missing part"))
            continue
        part = parts[label]
        local = anchor_part.pose(chassis, end).inverse() * part
        for c in anchor_part.stud_cutters(a, anchor_part.studs_stl(cfg, chassis, end), stud_d + 0.1):
            local = local + c  # fill the approved stud holes
        out += [_err("MECH-ANCHOR", label, m) for m in compare_with_stl(local, ref, tol_d, tol_v)]
        out += _anchor_holes(label, part, chassis, stud_d)
    if not out:
        out += _pair(parts, chassis)
    return out


def _anchor_holes(label, part, chassis, stud_d) -> list[checks.Finding]:
    """The chassis holes: diameter, distance, height below the shelf top. The stud holes: two, diameter stud_d."""
    a = chassis.anchor
    hs = checks.holes(part)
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


def _pair(parts, chassis) -> list[checks.Finding]:
    f, r = parts["anchor_front"].bounding_box(), parts["anchor_rear"].bounding_box()
    out = []
    span = f.max.X - r.min.X
    if abs(span - chassis.span) > NUM_TOL:
        out.append(_err("MECH-ANCHOR", "anchor pair", f"span {span:.3f} mm, need {chassis.span}"))
    mid = (f.max.X + r.min.X) / 2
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


# ---- MECH-LOCK (below the shelf) ---------------------------------------------------------------------------------


def wrench_zone(lock, cfg, chassis, x: float, y: float) -> Shape:
    """Room for an open-end wrench on a stud head below the shelf: a disc of the wrench width around the head, and
    a band of the same width from the head to the side of the car (the wrench handle)."""
    z_top = chassis.shelf_top_z - chassis.anchor.shelf_t
    h = lock.head_k + 2 * cfg["wrench_head_gap"]
    zc = z_top - h / 2
    reach = chassis.anchor.shelf_x / 2 + lock.wrench_w  # past the side of the shelf
    side = 1 if y >= 0 else -1
    zone = Pos(x, y, zc) * Cylinder(lock.wrench_w / 2, h)
    y_end = side * reach
    zone += Pos(x, (y + y_end) / 2, zc) * Box(lock.wrench_w, abs(y_end - y), h)
    return zone


def lock_below_shelf(asm, chassis, lock, cfg) -> list[checks.Finding]:
    parts = by_label(asm)
    out = []
    edge = chassis.span / 2
    head_r = lock.head_s / math.sqrt(3)  # hexagon: across corners / 2
    blockers = [p for lbl, p in parts.items() if lbl.startswith(("ref_chassis_zone", "anchor_"))]
    for x, y in anchor_part.studs_car(cfg):
        where = f"stud ({x:.1f}, {y:.1f})"
        from_edge = edge - abs(x - chassis.center_x)
        if from_edge - head_r <= chassis.free_from_edge + NUM_TOL:
            msg = f"head reaches {from_edge - head_r:.2f} mm from the chassis face, free zone starts at "
            out.append(_err("MECH-LOCK", where, msg + f"{chassis.free_from_edge} mm"))
        zone = wrench_zone(lock, cfg, chassis, x, y)
        for b in blockers:
            v = checks._volume(zone.intersect(b))
            if v > checks.VOL_TOL:
                out.append(_err("MECH-LOCK", where, f"no wrench room: {v:.2f} mm3 in {b.label}"))
    return out


@REGISTRY.gate("MECH-LOCK", roles=("chassis", "lock.deck"), summary="stud, wrench room, wing nut and fingers")
def _lock(ctx):
    return lock_below_shelf(ctx.asm, ctx.component("chassis"), ctx.component("lock.deck"), ctx.cfg)
