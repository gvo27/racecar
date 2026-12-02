# Handoff: Linux, GitHub, SolidWorks

1. Claude changes a model on the Linux VM and runs `make mech-test` and `make mech-check MODEL=<model>`.
2. Claude opens a PR. CI (`.github/workflows/mechanical.yml`) builds and checks each model again. It uploads the outputs as the run artifact `mech-outputs` (30 days).
3. The owner downloads `mech-outputs` from the Actions run of the PR and imports `<model>.step` in SolidWorks on the Win11 workstation:
   - Units: mm. Keep the STEP coordinates (see `conventions.md`).
   - Check the part names and colors, the fit to the reference envelopes (`ref_*`), and the printability.
   - Write the findings as a PR comment. A change goes back into the Python model, not into SolidWorks.
4. After the owner approves a design, Claude runs `make mech-release MODEL=<model> REV=<rev>`. It copies the checked files to `docs/mechanical/releases/<rev>/`. A release is frozen. A new change makes a new revision.

In a plan folder, each owner step (the SolidWorks review, a test print, a fit test) is a separate owner feature (format: `docs/plans/README.md`). It stays blocked until the owner gives a dated result. Outside a plan folder, the owner writes the result in the PR.

Generated files stay out of git, except an approved release. Git LFS is not used: one release is a few MB.

## What the owner measures
The car values in the models are `assumed` until the owner measures them. Give each value with the date:
- The four body posts: front to rear and left to right spacing (center to center), post diameter, the height of the stay top where each post starts, the post-top height, and the height of each body-clip hole above the ground. A clip hole must sit just above the deck top, or the deck can lift.
- The motor plate: the center of its 4-hole M3 pattern from the front body posts (front to rear, and left to right from the car center line), and the height of the plate top above the ground (`[motor_plate_position]`). The DC motor barrel (a cylinder along the car, beside the drive shaft): how high its top rises above the mount points, and its length and width relative to the 4 holes (`[motor_barrel]`). The motor plate is a flimsy plastic part (owner 2026-11-30). Do not use it as a structural mount.
- The battery holder bar (D1) top and the top of its two snap pins, above the ground.
- The top of the tub wall, and the ground clearance setting in use.
- The battery space: length, width, height, and its position (center offset to the left of the car center line).
- The wheels: track (hub center to hub center), tyre diameter and width, and the room the front tyres need when they steer.
- The camera model, when it is chosen.
- The filament of the workshop printer (`[material]` in `print.toml`), when the lab is ready.

## Owner steps at assembly
- The rev3 board underside is bare copper with `VBAT_RAW`. Put an insulating sheet (for example polyimide tape or fish paper) between the board and the standoffs and the deck.
- Battery swap: give each cable from the frame to the chassis (ESC, servo, battery) enough slack to put the frame aside.
- Frame rev1 and frame rev2 are unusable (owner 2026-11-30). Do not print them. Their steps are in git history. Status and reasons: `docs/archive/mechanical/README.md`.
- Heat-set inserts and thread-forming screws: make a test print of one standoff first. The hole sizes in `[fasteners]` are start values.
