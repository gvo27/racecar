# Reference parts

| File | Use |
| --- | --- |
| `tt02_anchor_owner.stl` | The owner anchor as printed and fitted (owner 2026-12-01). The source: MECH-ANCHOR compares the model with this mesh. |
| `tt02_anchor_owner.step` | The same anchor as an exact solid for SolidWorks, made from the parametric anchor (`parts/anchor.py`, `[anchor_owner]`). A test keeps it equal to the anchor that MECH-ANCHOR checks against the STL. |

The frame rev3 profile uses the extended anchor (`tt02_extended_anchors`: the shelf 1.5 mm higher for the chassis bolt washers). The unmodified anchor stays available: set `"chassis" = "tt02_owner_anchors"` in the profile.
