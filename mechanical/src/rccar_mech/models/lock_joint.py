"""Lock joint: the lock coupon geometry with a deck thickness that takes both the M4 and the M5 stud nut. It is the
small test joint of the fastener swap (only [profile.components] changes). Not printed for the car.
Parameters: config/lock_joint.toml."""

from rccar_mech.models.lock_coupon import STL_TOLERANCE, acceptance, build

__all__ = ["STL_TOLERANCE", "acceptance", "build"]
