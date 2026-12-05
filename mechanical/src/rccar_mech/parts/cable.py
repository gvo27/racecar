"""Cable holes of the rev3 deck: a rounded slot for each hole of the design file, sized for the whole plug of its
connector component (not only the wire). Car frame."""

from build123d import Pos, Rot, Shape, SlotCenterToCenter, extrude


def slot_size(plug, cfg: dict, print_cfg: dict) -> tuple[float, float]:
    """(length, width) of the slot. The width: the plug thickness, the clearance on each side and hole_comp (FDM holes
    print small). The straight part has the same allowance on the plug width, so that the rectangular plug does not
    meet the round ends: the length is the straight part plus the width."""
    extra = 2 * cfg["cable_clearance"] + print_cfg["limits"]["hole_comp"]
    width = plug.thickness + extra
    return plug.width + extra + width, width


def slot(x: float, y: float, along: str, length: float, width: float, z0: float, h: float) -> Shape:
    """A through slot (rounded ends) with its long axis along "x" or "y"."""
    s = extrude(SlotCenterToCenter(length - width, width), amount=h)
    turn = 0 if along == "x" else 90
    return Pos(x, y, z0) * Rot(0, 0, turn) * s


def cutters(cfg: dict, comp: dict, print_cfg: dict, z0: float) -> list[Shape]:
    out = []
    for h in cfg["cable_holes"]:
        length, width = slot_size(comp[h["connector"]], cfg, print_cfg)
        out.append(slot(h["x"], h["y"], h["along"], length, width, z0, cfg["deck_t"]))
    return out
