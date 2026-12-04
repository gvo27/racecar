"""Gates of the rangefinder seat and latch (issue #35). They measure the parts on the model: the seat parts on the
front anchor (the material above its shelf top), the reference body `ref_rangefinder`, the latch and its bolts."""

import math

from build123d import Cone, Pos, Rot

from rccar_mech import checks
from rccar_mech.frame_gates import BIG, _disc, _err, _face_holds, _plane_face, box_cut, by_label, vertical_holes
from rccar_mech.gates import REGISTRY

REF = "ref_rangefinder"
TOL = 1e-3


def _anchor_label(cfg) -> str:
    return f"anchor_{cfg['rf_end']}"


def body_box(asm):
    """The box of the reference rangefinder body without its header tab (the tab is on one side in Y)."""
    ref = by_label(asm).get(REF)
    return None if ref is None else ref.bounding_box()


def seat_parts(asm, comp, cfg) -> dict:
    """The seat parts (solids) on the front anchor: the material above its shelf top, split in solids. tab: the
    solid inside the canal length of the body; stop: behind the body; lip: in front of the body."""
    parts, ch, rf = by_label(asm), comp["chassis"], comp["rangefinder"]
    anchor, body = parts.get(_anchor_label(cfg)), body_box(asm)
    if anchor is None or body is None:
        return {}
    top = ch.shelf_top_z
    above = box_cut(anchor, z=(top, top + BIG))
    out = {}
    for s in above.solids() if above is not None else []:
        b = s.bounding_box()
        if b.max.X <= body.min.X + TOL:
            kind = "stop"
        elif b.min.X >= body.max.X - TOL:
            kind = "lip"
        elif (
            b.min.X >= body.max.X - rf.canal_len - 1.0
        ):  # 1 mm window behind the canal end: a tab that sits too far back
            kind = "tab"
        else:
            kind = f"unknown solid at x {b.center().X:.1f} y {b.center().Y:.1f}"
        if kind in out:
            kind = f"second {kind}"
        out[kind] = s
    return out


def _tab_findings(gate: str, where: str, name: str, t, h: float, rf, cfg, front_x: float) -> list[checks.Finding]:
    """A tab (box t, height h into its canal) fits the canal of the body: width at its height with the side gap,
    lower than the canal by the top gap, inside the canal length (front_x: the lens face)."""
    out = []
    half = rf.canal_width_at(h) / 2
    reach = max(abs(t.min.Y), abs(t.max.Y)) + cfg["rf_tab_side_gap"]
    if reach > half + TOL:
        out.append(_err(gate, where, f"{name} reaches {reach:.2f} from the canal axis, canal half width {half:.2f}"))
    if h > rf.canal_d - cfg["rf_tab_top_gap"] + TOL:
        out.append(_err(gate, where, f"{name} {h:.2f} high, canal {rf.canal_d:.2f} deep"))
    if t.min.X < front_x - rf.canal_len - TOL or t.max.X > front_x + TOL:
        out.append(_err(gate, where, f"{name} outside the canal length"))
    return out


def seat_findings(asm, comp, cfg) -> list[checks.Finding]:
    rf, ch = comp["rangefinder"], comp["chassis"]
    body = body_box(asm)
    where = _anchor_label(cfg)
    if body is None:
        return [_err("MECH-SEAT", REF, "missing part")]
    found = seat_parts(asm, comp, cfg)
    out = [_err("MECH-SEAT", where, f"no {k} found above the shelf") for k in ("tab", "stop", "lip") if k not in found]
    out += [_err("MECH-SEAT", where, f"{k} above the shelf") for k in found if k not in ("tab", "stop", "lip")]
    top, fit = ch.shelf_top_z, cfg["rf_fit"]
    if abs(body.min.Z - top) > TOL:
        out.append(_err("MECH-SEAT", REF, f"body bottom {body.min.Z:.2f}, not on the shelf top {top:.2f}"))
    if "tab" in found:
        t = found["tab"].bounding_box()
        canal_end = body.max.X - rf.canal_len
        out += _tab_findings("MECH-SEAT", where, "tab", t, t.max.Z - top, rf, cfg, body.max.X)
        if t.min.X < canal_end + TOL:
            out.append(_err("MECH-SEAT", where, f"tab starts {t.min.X - canal_end:.2f} from the canal end (behind it)"))
        elif t.min.X - canal_end > cfg["rf_tab_end_gap"] + TOL:
            out.append(_err("MECH-SEAT", where, f"tab {t.min.X - canal_end:.2f} ahead of the canal end: forward play"))
        r = cfg["rf_tab_fillet"]
        full = t.size.X * t.size.Y * t.size.Z
        want = full - 2 * (1 - math.pi / 4) * r * r * t.size.X
        got = found["tab"].volume
        if abs(got - want) > 0.01 * full:
            out.append(_err("MECH-SEAT", where, f"tab volume {got:.2f}, need {want:.2f} (fillet r {r})"))
    deck = by_label(asm).get("deck")
    if "stop" in found:
        s = found["stop"].bounding_box()
        if body.min.X - s.max.X < fit - TOL:
            out.append(_err("MECH-SEAT", where, f"rear stop {body.min.X - s.max.X:.2f} from the body, need {fit}"))
        gap = s.min.X - (deck.bounding_box().max.X if deck is not None else -1e9)
        if gap < cfg["rf_deck_gap"] - TOL:
            out.append(_err("MECH-SEAT", where, f"rear stop {gap:.2f} from the deck end, need {cfg['rf_deck_gap']}"))
    if "lip" in found:
        lp = found["lip"].bounding_box()
        lens_bottom = (rf.height_z - rf.lens_d) / 2
        if lp.min.X - body.max.X < fit - TOL:
            out.append(
                _err("MECH-SEAT", where, f"front lip {lp.min.X - body.max.X:.2f} from the lens face, need {fit}")
            )
        if lp.max.Z - top > lens_bottom - cfg["rf_lip_margin"] + TOL:
            msg = f"front lip {lp.max.Z - top:.2f} high, lens bottom {lens_bottom:.2f} (margin {cfg['rf_lip_margin']})"
            out.append(_err("MECH-SEAT", where, msg))
    return out


def beams(asm, comp, cfg) -> list:
    """The beam cone of each lens: from the aperture on the lens face, half the divergence, rf_beam_check long."""
    rf, body = comp["rangefinder"], body_box(asm)
    r0 = rf.aperture_d / 2
    length = cfg["rf_beam_check"]
    r1 = r0 + length * math.tan(math.radians(rf.divergence_deg / 2))
    zc = (body.min.Z + body.max.Z) / 2
    yc = (body.min.Y + body.max.Y) / 2 if body.size.Y <= rf.body_y + TOL else 0.0
    return [
        Pos(body.max.X, yc + s * rf.lens_pitch / 2, zc) * Rot(0, 90, 0) * Pos(0, 0, length / 2) * Cone(r0, r1, length)
        for s in (1, -1)
    ]


def beam_findings(asm, comp, cfg) -> list[checks.Finding]:
    if body_box(asm) is None:
        return [_err("MECH-BEAM", REF, "missing part")]
    out = []
    for cone in beams(asm, comp, cfg):
        for p in checks.parts(asm):
            if p.label == REF:
                continue
            v = checks.overlap(p, cone)
            if v > checks.VOL_TOL:
                out.append(
                    _err("MECH-BEAM", p.label, f"{v:.2f} mm3 in the beam of the lens at y {cone.center().Y:+.1f}")
                )
    return out


@REGISTRY.gate("MECH-SEAT", roles=("chassis", "rangefinder"), summary="rangefinder tab, rear stop and front lip")
def _seat(ctx):
    return seat_findings(ctx.asm, ctx.components, ctx.cfg)


@REGISTRY.gate("MECH-BEAM", roles=("rangefinder",), summary="the rangefinder beams are free of parts")
def _beam(ctx):
    return beam_findings(ctx.asm, ctx.components, ctx.cfg)


# ---- MECH-LATCH --------------------------------------------------------------------------------------------------
LATCH = "latch"


def latch_measures(asm, comp, cfg) -> dict:
    """Values measured on the model: the header gap, the leg gaps, the ceiling, the flange gap, the top tab, the bolt
    axes (latch holes in line with shelf holes), the grip and the bolt length, the boxes of the latch and the shelf."""
    parts, rf, ch, bolt = by_label(asm), comp["rangefinder"], comp["chassis"], comp["bolt.latch"]
    latch, ref, anchor = parts.get(LATCH), parts.get(REF), parts.get(_anchor_label(cfg))
    if latch is None or ref is None or anchor is None:
        return {}
    lb, top = latch.bounding_box(), ch.shelf_top_z
    lx = (lb.min.X, lb.max.X)
    body = box_cut(ref, x=lx).bounding_box()
    side = cfg["rf_header_side"]
    ys = (body.max.Y + TOL, BIG) if side > 0 else (-BIG, body.min.Y - TOL)
    header = box_cut(ref, x=(-BIG, lb.min.X), y=ys)
    zm = (body.min.Z + body.max.Z) / 2
    w = rf.canal_w_top / 2 + 0.5  # 0.5 mm past the canal edge: the roof and the legs, not the top tab
    roof = box_cut(latch, x=lx, y=(w, body.max.Y - 0.5), z=(zm, BIG))
    ceiling = roof.bounding_box().min.Z if roof is not None else math.inf
    # each leg over its full height: from the flange top to the ceiling, on its side of the top tab
    z0 = lb.min.Z + cfg["latch_flange_t"] + TOL
    sides = [box_cut(latch, x=lx, y=yr, z=(z0, ceiling - TOL)) for yr in ((w, BIG), (-BIG, -w))]
    left, right = ([s.bounding_box()] if s is not None else [] for s in sides)
    tab = box_cut(latch, x=lx, y=(-w - 1, w + 1), z=(ceiling - rf.canal_d - 0.5, ceiling))
    lh = vertical_holes(latch)
    ah = [h for h in vertical_holes(anchor) if abs(h.x - ch.center_x) > ch.span / 2]  # past the chassis face
    axes = [
        (h.x, h.y)
        for h in lh
        if any(math.hypot(h.x - k.x, h.y - k.y) < TOL and abs(h.diameter - k.diameter) < TOL for k in ah)
    ]
    flange_top = max((h.z + h.depth / 2 for h in lh), default=lb.min.Z)
    # flange cantilever: from the outer face of the leg to the bolt axis; closing the preload gap bends it
    outer = left[0].max.Y if left else lb.max.Y
    lever = min((abs(y) for _, y in axes), default=outer) - outer
    flange_t = flange_top - lb.min.Z
    gap = lb.min.Z - top
    strain = 3 * gap * flange_t / (2 * lever * lever) if lever > TOL else math.inf
    grip = flange_top - (top - ch.anchor.shelf_t)
    shelf = box_cut(anchor, z=(top - ch.anchor.shelf_t, top)).bounding_box()
    return {
        "latch_box": lb,
        "shelf_box": shelf,
        "body_top_z": body.max.Z,
        "body_front_x": body.max.X,
        "header_gap": lb.min.X - (header.bounding_box().max.X if header is not None else -math.inf),
        "leg_gaps": [b.min.Y - body.max.Y for b in left] + [body.min.Y - b.max.Y for b in right],
        "ceiling_z": ceiling,
        "flange_gap": gap,
        "flange_lever": lever,
        "flange_t": flange_t,
        "flange_strain": strain,
        "tab_box": tab.bounding_box() if tab is not None else None,
        "bolt_axes": axes,
        "extension_holes": len(ah),
        "flange_top_z": flange_top,
        "grip": grip,
        "bolt_length": bolt.length(grip),
    }


def latch_findings(asm, comp, cfg, strain_max: float) -> list[checks.Finding]:
    """MECH-LATCH on the measured values. strain_max: the bending strain limit of the print material."""
    m = latch_measures(asm, comp, cfg)
    if not m:
        return [_err("MECH-LATCH", LATCH, "missing latch, rangefinder or anchor")]
    rf, ch, bolt = comp["rangefinder"], comp["chassis"], comp["bolt.latch"]
    out = []
    g, lo, hi = m["header_gap"], cfg["latch_header_gap_min"], cfg["latch_header_gap_max"]
    if not lo - TOL <= g <= hi + TOL:
        out.append(_err("MECH-LATCH", LATCH, f"{g:.2f} mm in front of the header tab, need {lo} to {hi}"))
    if len(m["leg_gaps"]) != 2:
        out.append(_err("MECH-LATCH", LATCH, f"{len(m['leg_gaps'])} legs beside the body, need 2"))
    for gap in m["leg_gaps"]:
        if gap < cfg["rf_fit"] - TOL:
            out.append(_err("MECH-LATCH", LATCH, f"leg {gap:.2f} from the body, need {cfg['rf_fit']}"))
    if abs(m["ceiling_z"] - m["body_top_z"]) > TOL:
        out.append(_err("MECH-LATCH", LATCH, f"ceiling {m['ceiling_z'] - m['body_top_z']:+.2f} from the body top"))
    fg = m["flange_gap"]
    if not TOL < fg <= cfg["latch_preload_max"] + TOL:
        out.append(
            _err(
                "MECH-LATCH",
                LATCH,
                f"preload gap {fg:.2f} under the flanges, need > 0 and <= {cfg['latch_preload_max']}",
            )
        )
    if m["flange_strain"] > strain_max + 1e-9:
        msg = f"flange strain {m['flange_strain'] * 100:.1f} % to close the {fg:.2f} mm gap (lever {m['flange_lever']:.2f}), limit {strain_max * 100:.1f} %"
        out.append(_err("MECH-LATCH", LATCH, msg))
    t = m["tab_box"]
    if t is None:
        out.append(_err("MECH-LATCH", LATCH, "no top tab under the ceiling"))
    else:
        h = m["ceiling_z"] - t.min.Z
        out += _tab_findings("MECH-LATCH", LATCH, "top tab", t, h, rf, cfg, m["body_front_x"])
    if len(m["bolt_axes"]) != 2:
        out.append(_err("MECH-LATCH", LATCH, f"{len(m['bolt_axes'])} latch holes in line with a shelf hole, need 2"))
    if m["extension_holes"] != len(m["bolt_axes"]):
        n = m["extension_holes"]
        out.append(
            _err(
                "MECH-LATCH", _anchor_label(cfg), f"{n} holes past the chassis face, only the latch holes may be there"
            )
        )
    if m["bolt_length"] is None:
        need = bolt.min_length(m["grip"])
        out.append(_err("MECH-LATCH", LATCH, f"no store bolt for {need:.1f} mm (grip {m['grip']:.1f})"))
    margin = cfg["latch_head_margin"]
    head_r, nut_r = bolt.head_r + margin, bolt.nut_r + margin
    parts = by_label(asm)
    z_under = ch.shelf_top_z - ch.anchor.shelf_t
    for x, y in m["bolt_axes"]:
        p = (x, y, m["flange_top_z"])
        f = _plane_face(parts[LATCH], (0, 0, 1), p)
        if f is None or not _face_holds(f, _disc(p, (0, 0, 1), head_r)):
            out.append(
                _err("MECH-LATCH", f"bolt y {y:+.1f}", f"bolt head with its {margin} mm margin is not on the flange")
            )
        q = (x, y, z_under)
        f = _plane_face(parts[_anchor_label(cfg)], (0, 0, -1), q)
        if f is None or not _face_holds(f, _disc(q, (0, 0, -1), nut_r)):
            out.append(
                _err("MECH-LATCH", f"bolt y {y:+.1f}", f"nut with its {margin} mm margin is not on the shelf underside")
            )
    lb, sb = m["latch_box"], m["shelf_box"]
    if lb.min.X < sb.min.X - TOL or lb.max.X > sb.max.X + TOL or lb.min.Y < sb.min.Y - TOL or lb.max.Y > sb.max.Y + TOL:
        out.append(_err("MECH-LATCH", LATCH, "latch outside the shelf outline (top view)"))
    return out


@REGISTRY.gate(
    "MECH-LATCH", roles=("chassis", "rangefinder", "bolt.latch"), summary="rangefinder latch: header gap, clamp, bolts"
)
def _latch(ctx):
    return latch_findings(ctx.asm, ctx.components, ctx.cfg, ctx.facts["print.toml"]["material"]["snap_strain_max"])
