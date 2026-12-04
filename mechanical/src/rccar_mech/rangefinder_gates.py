"""Gates of the rangefinder seat and latch (issue #35). They measure the parts on the model: the seat parts on the
front anchor (the material above its shelf top), the reference body `ref_rangefinder`, the latch and its bolts."""

import math

from build123d import Box, Cone, Pos, Rot

from rccar_mech import checks
from rccar_mech.frame_gates import _err, as_shape, by_label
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
    above = as_shape(anchor.intersect(Pos(0, 0, top + 500) * Box(4000, 4000, 1000)))
    out = {}
    for s in above.solids() if above is not None else []:
        b = s.bounding_box()
        if b.max.X <= body.min.X + TOL:
            out["stop"] = s
        elif b.min.X >= body.max.X - TOL:
            out["lip"] = s
        elif b.min.X >= body.max.X - rf.canal_len - 1.0:
            out["tab"] = s
    return out


def seat_findings(asm, comp, cfg) -> list[checks.Finding]:
    rf, ch = comp["rangefinder"], comp["chassis"]
    body = body_box(asm)
    where = _anchor_label(cfg)
    if body is None:
        return [_err("MECH-SEAT", REF, "missing part")]
    found = seat_parts(asm, comp, cfg)
    out = [_err("MECH-SEAT", where, f"no {k} found above the shelf") for k in ("tab", "stop", "lip") if k not in found]
    top, fit = ch.shelf_top_z, cfg["rf_fit"]
    if abs(body.min.Z - top) > TOL:
        out.append(_err("MECH-SEAT", REF, f"body bottom {body.min.Z:.2f}, not on the shelf top {top:.2f}"))
    if "tab" in found:
        t = found["tab"].bounding_box()
        canal_end = body.max.X - rf.canal_len
        h = t.max.Z - top
        half = rf.canal_width_at(h) / 2
        reach = max(abs(t.min.Y), abs(t.max.Y)) + cfg["rf_tab_side_gap"]
        if reach > half + TOL:
            out.append(
                _err("MECH-SEAT", where, f"tab reaches {reach:.2f} from the canal axis, canal half width {half:.2f}")
            )
        if h > rf.canal_d - cfg["rf_tab_top_gap"] + TOL:
            out.append(_err("MECH-SEAT", where, f"tab {h:.2f} high, canal {rf.canal_d:.2f} deep"))
        if t.min.X < canal_end + TOL:
            out.append(_err("MECH-SEAT", where, f"tab starts {t.min.X - canal_end:.2f} from the canal end (behind it)"))
        elif t.min.X - canal_end > cfg["rf_tab_end_gap"] + TOL:
            out.append(_err("MECH-SEAT", where, f"tab {t.min.X - canal_end:.2f} ahead of the canal end: forward play"))
        if t.max.X > body.max.X + TOL:
            out.append(_err("MECH-SEAT", where, "tab goes past the lens face"))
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
