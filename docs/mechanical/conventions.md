# Mechanical conventions

## Units and frame
- All lengths are in millimeters. Angles in the code are in degrees, unless a name says `rad`. The STEP files are written in mm.
- Frame of a model on the car: X forward, Y left, Z up (ROS REP-103, the same as `base_link`). The origin is the center of the four body posts, at ground level. A test part uses its own center.
- SolidWorks uses Y up by default. On import, keep the STEP coordinates. Do not let SolidWorks move the part to its origin. Then the coordinates in the report match the CAD.

## Sources of values
- Facts (`mechanical/config/print.toml`, and later `hardware.toml`): each table has `status` (`confirmed` or `assumed`) and `source`, like the lab file of the mill. The loader rejects a table without them. An `assumed` value stays assumed until a measurement, a datasheet or a dated statement of the owner confirms it.
- Design parameters (`mechanical/src/<design>/config/<model>.toml`): values that the designer chooses. They have no status.
- Layout: one folder for each design in `mechanical/src/<design>/` (model modules, `config/`, `tests/`, `views/`). The shared library `mechanical/src/rccar_mech/`, the shared facts `mechanical/config/` and the reusable test suites `mechanical/tests/suites/` know no design. The rules are in `mechanical/src/rccar_mech/models/__init__.py`, and `mechanical/tests/test_layout.py` checks them.
- The rev3 board geometry comes from `pcb/src/rc_power_board.kicad_pcb` at run time. No copy goes into the CAD code.

## Assembly, labels and colors
- A model is a `Compound` assembly. Each printed part has a plain label, for example `deck`.
- A reference envelope has a label that starts with `ref_`, for example `ref_pi5`. It shows a board, the battery or a chassis part for the clearance checks. It is never printed.
- The STEP file holds the whole assembly with the labels and the colors. The STL file holds only the printed parts.
- STEP keeps no feature history. SolidWorks gets plain solids (B-rep). A change goes back into the Python model, not into SolidWorks.

## Files of one build (`build/mech/<model>/`)
| File | Use |
| --- | --- |
| `<model>.step` | SolidWorks review (primary deliverable) |
| `<model>_<part>.stl` | Slicer only (binary), one file per printed part |
| `<model>_{top,front,side,iso}.svg` | Line views with hidden lines |
| `<model>_iso.png` | Shaded iso view for the PR |
| `<model>_top.png` | Near top view of the printed parts (engraved labels) |
| `report.json` | Bounding box, volume, mass estimate, center of gravity, holes, findings, assumed tables, file hashes |

## Check ids
| Id | Check |
| --- | --- |
| MECH-VALID | Each part is a valid solid with a volume |
| MECH-LABEL | Each leaf part has a label, and no two parts have the same label |
| MECH-HOLE | The holes are at the expected positions and diameters (no missing hole, no extra hole) |
| MECH-WALL | The wall from each hole to the other faces is at least `min_wall` (`print.toml`) |
| MECH-INTERFERE | No two parts (printed or `ref_`) overlap |
| MECH-CLEAR | A named pair keeps its minimum gap (model acceptance) |
| MECH-HEIGHT | The printed parts stay below the top height of the design file (model acceptance) |
| MECH-SNAP | The bending strain of a snap hook is at most `snap_strain_max` (`print.toml`) (model acceptance; only in the archived frame rev2) |
| MECH-BED | Each printed part fits the print bed |
| MECH-MESH | The STL is watertight and its winding is consistent |
| MECH-STEP | The STEP file read back has the model volume, bounding box and part labels |
| MECH-EXPORT | The STEP and STL files exist |
| MECH-ACCEPT | Gate that runs the `acceptance()` of the model. Its findings keep their own ids (for example MECH-HOLE) |
| MECH-PARTS | A part that the model needs is missing (model acceptance) |
| MECH-ANCHOR | The owner anchor pair equals the owner STL and the anchor facts (frame rev3) |
| MECH-LOCK | The deck stud locks: head and wrench room below the shelf, bolt length, pocket and hole gaps, wall above the pocket, washer on the deck, wing sweep and finger room (frame rev3) |
| MECH-MATE | Each stud axis goes through a shelf hole and a deck hole or slot of the clearance size, and the deck rests on each shelf (frame rev3) |
| MECH-CONT | Each printed part is one solid, and each carried part has a path of touching parts to the chassis (frame rev3) |
| MECH-PATH | The deck lifts off the studs with no collision, also with the rear studs at the span tolerance (frame rev3) |
| MECH-MOUNT | The deck has each payload mount hole (board files, lidar datasheet, placement of the design file), and a store screw fits the lidar insert (frame rev3) |
| MECH-FOV | The lidar sits on the deck top, no other part reaches its optical band, and the lidar is the highest part. Its ports point to the car center (frame rev3) |
| MECH-CABLE | Each plug with its clearance goes through its cable hole, the plug column and the lidar plug zone are free, and the holes keep their distance from the edge and from other holes (frame rev3) |
| MECH-TEXT | Each hole group has an engraved label with the thread, the kind (CLR, INS, PIL) and the size measured in the model; the label is on the deck, away from holes, not under a part, with a mean stroke of at least `min_text_stroke` (frame rev3) |
| MECH-FOOT | In the top view, the printed and carried parts are inside the vehicle footprint, clear of the tyre envelopes, and no wider than the shelf above the anchors (frame rev3) |
| MECH-RANGE | The fit gates pass again at both ends of the range (`<key>_range` in the fact file) of each assumed value of `range_checks`. An assumed value without a range gives `not_checked` (frame rev3) |
| MECH-SEAT | The rangefinder seat on the front anchor: the canal tab, the rear stop and the front lip fit the body, the deck and the lenses, measured on the model (rangefinder seat) |
| MECH-BEAM | No part is in the beam cone of each rangefinder lens (rangefinder seat) |
| MECH-LATCH | The rangefinder latch: 2 to 4 mm in front of the header tab, legs clear of the body, ceiling on the body, a preload gap under the flanges, the top tab in the canal, bolts and nuts with their margins (rangefinder seat) |

## Gates and profiles
- `make mech-check` runs gates (`mechanical/src/rccar_mech/gates.py`). A gate is one registered check with an id, the roles that it needs and a function that returns findings.
- A profile is the `[profile]` table of the design file. `gates` lists the gate ids. `[profile.components]` maps each role (for example `lock.deck`) to a component name. The text before the dot is the kind. The contract of the kind lists the attributes that a component must have. A model without a profile runs the base gates (`gates.BASE_GATES`).
- Each gate gives one state: `pass`, `fail` (an error finding), `error` (unknown gate, missing role or crash), `not_applicable`, or `not_checked` (a value is not measured). `report.json` lists the states in `gates` and `not_checked`.
- Exit codes of `mech-check`: 2 when a gate has the state `error`, 1 when there is an error finding, else 0. `make mech-release` also exits 1 when a gate is `not_checked`.
