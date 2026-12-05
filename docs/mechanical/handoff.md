# Handoff: Linux, GitHub, SolidWorks

1. Claude changes a model on the Linux VM and runs `make mech-test` and `make mech-check MODEL=<model>`.
2. Claude opens a PR. CI (`.github/workflows/mechanical.yml`) builds and checks each model again. It uploads the outputs as the run artifact `mech-outputs` (30 days).
3. The owner imports `mechanical/src/<design>/views/<model>.step` of the PR branch (or `<model>.step` of the run artifact `mech-outputs`) in SolidWorks on the Win11 workstation:
   - Units: mm. Keep the STEP coordinates (see `conventions.md`).
   - Check the part names and colors, the fit to the reference envelopes (`ref_*`), and the printability.
   - Write the findings as a PR comment. A change goes back into the Python model, not into SolidWorks.
4. After the owner approves a design, Claude runs `make mech-release MODEL=<model> REV=<rev>`. It copies the checked files to `docs/mechanical/releases/<rev>/`. A release is frozen. A new change makes a new revision.

Generated files stay out of git, except an approved release and the views. The views are in `mechanical/src/<design>/views/` for each model of each design of `VIEW_DESIGNS` (Makefile): the assembly STEP, the full-system STEP on a staged chassis (for viewing), one STEP for each printed part (for printing), the iso images and the labeled views. The staged chassis (tyres, battery and holder, motor barrel) uses the `assumed` values of `hardware.toml`. It is not a fit check. `make views` writes them before each push of a CAD change, and `make checks` fails when they are stale. Git LFS is not used: one release is a few MB.

## What the owner measures
The car values in the models are `assumed` until the owner measures them. Give each value with the date. Frame rev3 (`mechanical/config/hardware.toml`; each assumed fit value has a `<key>_range` until it is measured):
- `[anchor_height]`: the shelf top above the ground. It sets every height in the report.
- `[wheels]`: track (hub center to hub center), tyre diameter and width, the room the front tyres need when they steer, and the axle positions relative to the anchor pair (`axle_offset_x`; the wheelbase setting, 257 or 251 mm).
- `[deck_lock]`: the bought M4 wing nut (span over the wings, height), the open-end wrench head width for the 7 mm bolt head, the bolt lengths in the store.
- `[fasteners]`: the heat-set insert (make and length) and the screw types.
- `[mapper_ears]`, `[mapper_mass]`: the lidar ear plate (thickness, width, reach), the port side, and the weight. The shape of the lidar base (fins under it).
- `[jst_xh_count]`, `[plug_usb_a]`, `[plug_rj45]`: the JST series and pin count of the cables through the deck, and the largest USB-A and RJ45 plugs.
- `[rangefinder_fit]`: the header tab position from the back face of the rangefinder (5.51 and 7.11 mm, scaled), and the cable-tie canal: length from the lens face, width at the face and at the bottom, depth. `[latch_bolt]`: the M3 bolt type and the store lengths.
- `[pcb_rev3_heights]`, `[pi5_heights]`: the tallest part above each board and the solder side below it.
- The filament of the workshop printer (`[material]` in `print.toml`), and the usable bed area in the slicer.

Archived frames rev1 and rev2 also used the body posts, the motor plate and the battery holder (tables still in `hardware.toml`). Frame rev3 does not use them.

## Owner steps at assembly
- The rev3 board underside is bare copper with `VBAT_RAW`. Put an insulating sheet (for example polyimide tape or fish paper) between the board and the standoffs and the deck.
- Battery swap: give each cable from the frame to the chassis (ESC, servo, battery) enough slack to put the frame aside.
- Frame rev1 and frame rev2 are unusable (owner 2026-11-30). Do not print them. Their steps are in git history. Status and reasons: `docs/archive/mechanical/README.md`.
- Heat-set inserts and thread-forming screws: make a test print of one standoff first. The hole sizes in `[fasteners]` are start values. The lidar insert holes go through the deck: press each insert flush from the top with the deck on a flat plate.
- The mass in `report.json` is for solid parts (100 % infill). With normal infill the printed parts weigh less.
