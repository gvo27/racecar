# mechanical/: 3D-printed parts (build123d)

Parametric CAD of the printed mounts for the Tamiya TT-02: the frame for the Pi 5 and the power board, and the sensor rail blocks. Claude designs and checks the parts on Linux. The owner reviews the STEP file in SolidWorks.

![Frame rev3, iso view](views/frame_rev3_iso.png)

Views for human viewing (`make views` writes them, `make checks` fails when they are stale): [views/](views/). Frame rev3: [assembly STEP](views/frame_rev3.step) for viewing; one STEP per printed part for printing: [deck](views/frame_rev3_deck.step), [front anchor](views/frame_rev3_anchor_front.step), [rear anchor](views/frame_rev3_anchor_rear.step), [rangefinder latch](views/frame_rev3_latch.step). Anchor-to-chassis washer with its dimensions: [anchor_washer](views/frame_rev3_anchor_washer_iso.png). Rangefinder seat and latch with their dimensions: [rangefinder](views/frame_rev3_rangefinder_iso.png). Lock test prints: [lock_coupon STEP](views/lock_coupon.step) ([iso](views/lock_coupon_iso.png)), [lock_joint STEP](views/lock_joint.step) ([iso](views/lock_joint_iso.png)).

```
make cad-image                      # one time: the CAD image (docker)
make mech-test                      # lint + tests
make mech-check MODEL=test_bracket  # build + check -> build/mech/<MODEL>/ (STEP, STL, SVG, iso PNG, report.json)
```

- `src/rccar_mech/`: the library (params, checks, export, render, diff) and `models/`, one module per model. The current frame is `frame_rev3`. Frame rev1 and frame rev2 are unusable and archived in `docs/archive/mechanical/`.
- `config/`: `print.toml` (print limits, `assumed`), one design file per model.
- Conventions, units, frame and the SolidWorks handoff: [docs/mechanical/](../docs/mechanical/README.md).
- `COLCON_IGNORE` keeps this folder out of the ROS 2 build.
