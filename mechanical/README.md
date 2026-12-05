# mechanical/: 3D-printed parts (build123d)

Parametric CAD of the printed mounts for the Tamiya TT-02: the frame for the Pi 5 and the power board, and the sensor rail blocks. Claude designs and checks the parts on Linux. The owner reviews the STEP file in SolidWorks.

![Frame rev3 on the staged chassis, iso view](src/frame_rev3/views/frame_rev3_system_iso.png)

Views for human viewing (`make views` writes them, `make checks` fails when they are stale): [src/frame_rev3/views/](src/frame_rev3/views/). Frame rev3: [full system STEP](src/frame_rev3/views/frame_rev3_system.step) on a staged chassis (tyres, battery, motor; for viewing only); [assembly STEP](src/frame_rev3/views/frame_rev3.step) ([iso](src/frame_rev3/views/frame_rev3_iso.png)); one STEP per printed part for printing: [deck](src/frame_rev3/views/frame_rev3_deck.step), [front anchor](src/frame_rev3/views/frame_rev3_anchor_front.step), [rear anchor](src/frame_rev3/views/frame_rev3_anchor_rear.step), [rangefinder latch](src/frame_rev3/views/frame_rev3_latch.step). Labeled views: [anchor_washer](src/frame_rev3/views/frame_rev3_anchor_washer_iso.png), [rangefinder](src/frame_rev3/views/frame_rev3_rangefinder_iso.png). Lock test prints (one anchor, the deck end and two studs, to test the wing-nut lock): [lock_coupon STEP](src/frame_rev3/views/lock_coupon.step) ([iso](src/frame_rev3/views/lock_coupon_iso.png)), [lock_joint STEP](src/frame_rev3/views/lock_joint.step) ([iso](src/frame_rev3/views/lock_joint_iso.png)).

```
make cad-image                      # one time: the CAD image (docker)
make mech-test                      # lint + tests
make mech-list                      # model names
make mech-check MODEL=test_bracket  # build + check -> build/mech/<MODEL>/ (STEP, STL, SVG, iso PNG, report.json)
```

- `src/rccar_mech/`: the shared library (params, components, gates, parts, refs, checks, export, render, diff) and the model registry. It knows no design.
- `src/<design>/`: one folder for each design: its model modules, `config/` (design files), `tests/` and `views/`. The current design is `frame_rev3`. To start a new design, add a folder (layout rules: `src/rccar_mech/models/__init__.py`). Frame rev1 and frame rev2 are unusable and archived in `docs/archive/mechanical/`.
- `config/`: the shared facts (`hardware.toml`, `print.toml`) and the design file of the library test part. `reference/`: the owner anchor files.
- `tests/`: the library tests and `suites/`, reusable test suites that a design binds with a fixture.
- Conventions, units, frame and the SolidWorks handoff: [docs/mechanical/](../docs/mechanical/README.md).
- `COLCON_IGNORE` keeps this folder out of the ROS 2 build.
