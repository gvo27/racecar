"""Components of the frame designs. Each one reads its facts (hardware.toml, print.toml, the board file, bd_warehouse)
and meets the contract of its kind (gates.Components). A profile selects them by role. Units mm.

Kinds: lock (a deck stud lock), screw (a sensor screw), sensor, chassis, board, connector, rangefinder, bolt.
"""

import dataclasses
import math
from dataclasses import dataclass

from bd_warehouse.fastener import CounterSunkScrew, HexHeadScrew, HexNut, PlainWasher

from rccar_mech import kicad, params, refs
from rccar_mech.gates import COMPONENTS

COMPONENTS.contract(
    "lock",
    (
        "thread_d",
        "pitch",
        "clear_d",
        "head_k",
        "head_s",
        "nut_m",
        "nut_s",
        "washer_od",
        "washer_t",
        "wing_span",
        "wing_h",
        "wing_m",
        "finger_room",
        "wrench_w",
        "lengths",
    ),
)
COMPONENTS.contract("screw", ("thread_d", "head_d", "head_k", "insert_d", "insert_depth", "lengths"))
COMPONENTS.contract(
    "sensor",
    ("body", "height", "window_z0", "window_z1", "ear_spacing", "ear_hole", "ear_csk_d", "ear_t", "ear_w", "ear_reach"),
)
COMPONENTS.contract(
    "chassis",
    ("anchor", "span", "center_x", "shelf_top_z", "free_from_edge", "wheelbase", "track", "tyre_d", "tyre_w"),
)
COMPONENTS.contract("board", ("width", "length", "thickness", "holes", "top", "bottom", "standoff_min"))
COMPONENTS.contract("connector", ("width", "thickness"))


def _hw(facts: dict) -> dict:
    return facts.get("hardware.toml") or params.load_facts(params.config_path("hardware.toml"))


def _pitch(thread: str) -> float:
    return float(thread.split("-")[1])


def _thread_d(thread: str) -> float:
    """ "M4-0.7" -> 4.0"""
    return float(thread[1:].split("-")[0])


def _store_length(lengths, need: float) -> float | None:
    """The shortest store length that is at least need, or None."""
    return next((x for x in sorted(lengths) if x >= need - 1e-9), None)


def hex_corner_r(s: float) -> float:
    """Half the across-corners size of a hex with s across the flats."""
    return s / math.cos(math.pi / 6) / 2


def _washer(size: str, kind: str, table: dict, prefix: str) -> dict:
    """Washer sizes: an ISO type from bd_warehouse, or a DIN 433 small washer from the facts (<prefix>_d1, _d2, _h)."""
    if kind == "din433":
        return {k: table[f"{prefix}_{k}"] for k in ("d1", "d2", "h")}
    return PlainWasher(size, kind).washer_data


@dataclass(frozen=True)
class StudLock:
    """A hex bolt up through the shelf, held by a washer and a hex nut (the stud), and a washer and a wing nut on
    the deck. The bolt, nut and washer sizes are the ISO tables of bd_warehouse."""

    name: str
    thread: str
    thread_d: float
    pitch: float
    clear_d: float
    head_k: float
    head_s: float
    nut_m: float
    nut_s: float
    washer_id: float
    washer_od: float
    washer_t: float
    head_washer_od: float
    head_washer_t: float
    top_washer_id: float
    top_washer_od: float
    top_washer_t: float
    wing_span: float
    wing_h: float
    wing_m: float
    finger_room: float
    wrench_w: float
    lengths: tuple[float, ...]

    def min_length(self, grip: float) -> float:
        """Shortest bolt for a grip (head washer + shelf + deck + top washer): full wing nut thread + 2 pitches."""
        return grip + self.wing_m + 2 * self.pitch

    def length(self, grip: float) -> float | None:
        """The shortest store length for the grip, or None when no store length is long enough."""
        return _store_length(self.lengths, self.min_length(grip))


def stud_lock(facts: dict, table: str = "deck_lock") -> StudLock:
    lk = _hw(facts)[table]
    t = lk["thread"]
    screw = HexHeadScrew(t, 20, "iso4017", simple=True).screw_data
    nut = HexNut(t, "iso4032", simple=True).nut_data
    size = t.split("-")[0]
    washer = _washer(size, lk["stud_washer"], lk, "stud_washer")
    head_w = PlainWasher(size, lk["head_washer"]).washer_data
    top_w = PlainWasher(lk.get("top_washer_size", size), lk["top_washer"]).washer_data
    return StudLock(
        name=f"{table}_{t}",
        thread=t,
        thread_d=_thread_d(t),
        pitch=_pitch(t),
        clear_d=lk["clear_d"],
        head_k=screw["k"],
        head_s=screw["s"],
        nut_m=nut["m"],
        nut_s=nut["s"],
        washer_id=washer["d1"],
        washer_od=washer["d2"],
        washer_t=washer["h"],
        head_washer_od=head_w["d2"],
        head_washer_t=head_w["h"],
        top_washer_id=top_w["d1"],
        top_washer_od=top_w["d2"],
        top_washer_t=top_w["h"],
        wing_span=lk["wing_span"],
        wing_h=lk["wing_h"],
        wing_m=lk["wing_m"],
        finger_room=lk["finger_room"],
        wrench_w=lk["wrench_w"],
        lengths=tuple(lk["lengths"]),
    )


@dataclass(frozen=True)
class CskScrew:
    """An ISO 10642 countersunk screw into a heat-set insert in the deck."""

    name: str
    thread_d: float
    head_d: float
    head_k: float
    insert_d: float
    insert_depth: float
    lengths: tuple[float, ...]


def m3_csk_insert(facts: dict) -> CskScrew:
    hw = _hw(facts)
    f, ls = hw["fasteners"], hw["lidar_screw"]
    t = ls["thread"]
    data = CounterSunkScrew(t, 10, "iso10642", simple=True).screw_data
    lengths = tuple(x for x in ls["lengths"] if data["short"] <= x <= data["long"])
    return CskScrew(
        "m3_csk_insert", _thread_d(t), data["dk"], data["k"], f["m3_insert_hole"], f["m3_insert_depth"], lengths
    )


@dataclass(frozen=True)
class Lidar:
    name: str
    body: float
    height: float
    window_z0: float
    window_z1: float
    ear_spacing: float
    ear_hole: float
    ear_csk_d: float
    ear_t: float
    ear_w: float
    ear_reach: float
    ports_side: int
    mass_g: float | None


def slamtec_mapper(facts: dict) -> Lidar:
    hw = _hw(facts)
    m, e = hw["mapper"], hw["mapper_ears"]
    return Lidar(
        "slamtec_mapper",
        m["body"],
        m["height"],
        m["window_z0"],
        m["window_z1"],
        m["ear_spacing"],
        m["ear_hole"],
        m["ear_csk_d"],
        e["thickness"],
        e["width"],
        e["reach"],
        e["ports_side"],
        hw["mapper_mass"].get("mass_g"),
    )


@dataclass(frozen=True)
class AnchorGeometry:
    stl: str
    shelf_x: float
    shelf_y: float
    shelf_t: float
    leg_x0: float
    leg_x1: float
    leg_t: float
    depth: float
    hole_d: float
    hole_x: float
    hole_z: float


@dataclass(frozen=True)
class Chassis:
    name: str
    anchor: AnchorGeometry
    span: float
    center_x: float
    shelf_top_z: float
    free_from_edge: float
    wheelbase: float
    track: float
    tyre_d: float
    tyre_w: float
    steer_margin: float
    axle_offset_x: float
    owner_anchor: AnchorGeometry  # the owner STL geometry (equal to anchor when the anchor is not extended)
    shelf_raise: float  # the shelf is this much higher above the chassis holes than on the owner anchor
    leg_extra: float  # the legs reach this much lower than on the owner anchor
    bolt_washer_od: float  # washer of the anchor-to-chassis bolts, on the inner face of each leg
    bolt_washer_t: float
    washer_margin: float


def tt02_owner_anchors(facts: dict, extend: bool = False) -> Chassis:
    """The owner anchors as printed and fitted. extend: raise the shelf and lengthen the legs by the minimum that
    gives each anchor-to-chassis washer the margin of [anchor_bolts] on the leg face (the chassis holes stay)."""
    hw = _hw(facts)
    owner = AnchorGeometry(**{k: v for k, v in hw["anchor_owner"].items() if k not in ("status", "source")})
    sp, h, w, ab = hw["anchor_span"], hw["anchor_height"], hw["wheels"], hw["anchor_bolts"]
    bw = _washer(ab["thread"].split("-")[0], ab["washer"], ab, "washer")
    r, m = bw["d2"] / 2, ab["margin"]
    raise_, extra = 0.0, 0.0
    if extend:
        raise_ = max(0.0, (owner.hole_z + r + m) + owner.shelf_t)  # washer top + margin up to the shelf underside
        extra = max(0.0, -(owner.hole_z - r - m) - owner.depth)
    anchor = dataclasses.replace(owner, hole_z=owner.hole_z - raise_, depth=owner.depth + raise_ + extra)
    return Chassis(
        "tt02_extended_anchors" if extend else "tt02_owner_anchors",
        anchor,
        sp["span"],
        h["center_x"],
        h["shelf_top_z"] + raise_,
        sp["free_from_edge"],
        hw["tt02"]["wheelbase"],
        w["track"],
        w["tyre_d"],
        w["tyre_w"],
        w["steer_margin"],
        w["axle_offset_x"],
        owner,
        raise_,
        extra,
        bw["d2"],
        bw["h"],
        m,
    )


@dataclass(frozen=True)
class Board:
    """A board in its own frame: center at the origin, bottom at z = 0, `width` along x, `length` along y."""

    name: str
    width: float
    length: float
    thickness: float
    holes: tuple[tuple[float, float, float], ...]
    top: float
    bottom: float
    standoff_min: float
    port_overhang: float


def pcb_rev3(facts: dict) -> Board:
    hw = _hw(facts)
    b = kicad.read_board(params.repo_path(hw["pcb_rev3"]["board"]))
    h = hw["pcb_rev3_heights"]
    holes = tuple((x.x, x.y, x.d) for x in b.holes)
    t = hw["pcb_rev3"]["thickness"]
    return Board("pcb_rev3", b.width, b.height, t, holes, h["top"], h["bottom"], h["standoff_min"], 0.0)


def pi5(facts: dict) -> Board:
    """The Pi 5 turned so that its 85 mm side is along y (the ports at +y)."""
    hw = _hw(facts)
    p, h = hw["pi5"], hw["pi5_heights"]
    holes = tuple((-y, x, d) for x, y, d in refs.pi5_holes(hw))
    t = h["thickness"]
    return Board("pi5", p["width"], p["length"], t, holes, h["top"], h["bottom"], 0.0, p["port_overhang"])


@dataclass(frozen=True)
class Plug:
    """The largest cross-section of a plug (with its housing or overmold) that must go through a hole."""

    name: str
    width: float
    thickness: float


def jst_xh(facts: dict) -> Plug:
    hw = _hw(facts)
    j, n = hw["jst_xh"], hw["jst_xh_count"]["pins"]
    return Plug(f"jst_xh_{n}", j["pitch"] * (n - 1) + j["c_extra"], j["depth"])


def usb_a_and_rj45(facts: dict) -> Plug:
    """One hole for both plugs: the envelope of the two cross-sections."""
    hw = _hw(facts)
    u, r = hw["plug_usb_a"], hw["plug_rj45"]
    return Plug("usb_a_rj45", max(u["width"], r["width"]), max(u["thickness"], r["thickness"]))


COMPONENTS.add("lock", "m4_stud_wing", stud_lock)
COMPONENTS.add("lock", "m5_stud_wing", lambda facts: stud_lock(facts, "deck_lock_m5"))
COMPONENTS.add("screw", "m3_csk_insert", m3_csk_insert)
COMPONENTS.add("sensor", "slamtec_mapper", slamtec_mapper)
COMPONENTS.add("chassis", "tt02_owner_anchors", tt02_owner_anchors)
COMPONENTS.add("chassis", "tt02_extended_anchors", lambda facts: tt02_owner_anchors(facts, extend=True))
COMPONENTS.add("board", "pcb_rev3", pcb_rev3)
COMPONENTS.add("board", "pi5", pi5)
COMPONENTS.add("connector", "jst_xh", jst_xh)
COMPONENTS.add("connector", "usb_a_rj45", usb_a_and_rj45)


@dataclass(frozen=True)
class Rangefinder:
    """The rangefinder lying with its lens face forward (+X): body_y along Y without the header tab, height_z, depth_x
    along the beam. Header tab and canal positions from the back face (x = 0 at the back face)."""

    name: str
    overall_y: float
    body_y: float
    header_h: float
    height_z: float
    lens_d: float
    lens_pitch: float
    depth_x: float
    aperture_d: float
    divergence_deg: float
    mass_g: float
    header_x0: float
    header_t: float
    canal_len: float
    canal_d: float
    canal_w_top: float
    canal_w_bottom: float

    @property
    def header_out(self) -> float:
        return self.overall_y - self.body_y

    @property
    def header_x1(self) -> float:
        """Front face of the header tab from the back face."""
        return self.header_x0 + self.header_t

    def canal_width_at(self, depth: float) -> float:
        """Width of the V canal at a depth below the face (linear from the top width to the bottom width)."""
        return self.canal_w_top - (self.canal_w_top - self.canal_w_bottom) * depth / self.canal_d


def rangefinder(facts: dict) -> Rangefinder:
    hw = _hw(facts)
    body = {k: v for k, v in hw["rangefinder_body"].items() if k not in ("status", "source")}
    fit = {k: v for k, v in hw["rangefinder_fit"].items() if k not in ("status", "source") and not k.endswith("_range")}
    return Rangefinder("rangefinder", **body, **fit)


@dataclass(frozen=True)
class ThroughBolt:
    """An ISO 4017 hex bolt down through a printed part and a shelf, held by an ISO 4032 hex nut below (bd_warehouse)."""

    name: str
    thread_d: float
    pitch: float
    clear_d: float
    head_s: float
    head_k: float
    nut_m: float
    nut_s: float
    lengths: tuple[float, ...]

    def min_length(self, grip: float) -> float:
        """Shortest bolt for a grip: the full nut thread + 2 pitches."""
        return grip + self.nut_m + 2 * self.pitch

    @property
    def head_r(self) -> float:
        return hex_corner_r(self.head_s)

    @property
    def nut_r(self) -> float:
        return hex_corner_r(self.nut_s)

    def length(self, grip: float) -> float | None:
        return _store_length(self.lengths, self.min_length(grip))


def m3_through(facts: dict) -> ThroughBolt:
    lb = _hw(facts)["latch_bolt"]
    t = lb["thread"]
    screw = HexHeadScrew(t, 10, "iso4017", simple=True).screw_data
    nut = HexNut(t, "iso4032", simple=True).nut_data
    return ThroughBolt(
        "m3_through",
        _thread_d(t),
        _pitch(t),
        lb["clear_d"],
        screw["s"],
        screw["k"],
        nut["m"],
        nut["s"],
        tuple(lb["lengths"]),
    )


COMPONENTS.contract(
    "rangefinder",
    ("body_y", "height_z", "depth_x", "aperture_d", "divergence_deg", "header_x0", "header_t", "canal_len", "canal_d"),
)
COMPONENTS.contract("bolt", ("thread_d", "pitch", "clear_d", "head_s", "head_k", "nut_m", "nut_s", "lengths"))
COMPONENTS.add("rangefinder", "rangefinder", rangefinder)
COMPONENTS.add("bolt", "m3_through", m3_through)
