"""Lock coupon: one owner anchor, the end of the deck over it, two studs with wing nuts. A test print of the lock
(owner-fit) and the small joint of the swap test (another fastener size: only the profile changes).
Parameters: config/lock_coupon.toml (the same keys as frame_rev3.toml, plus coupon_x0)."""

from build123d import Box, Compound, Pos

from rccar_mech.models import frame_rev3 as frame

STL_TOLERANCE = frame.STL_TOLERANCE


def build(cfg: dict) -> Compound:
    facts, comp = frame.resolve(cfg)
    ch, lk, pr = comp["chassis"], comp["lock.deck"], facts["print.toml"]
    full = frame.deck(ch, lk, cfg, pr)
    big = 1000.0
    keep = Pos(cfg["coupon_x0"] + big / 2, 0, ch.shelf_top_z) * Box(big, big, big)
    return frame.assemble(ch, lk, cfg, pr, replace={"deck": full & keep})


def acceptance(asm: Compound, cfg: dict) -> list:
    return frame.acceptance(asm, cfg)
