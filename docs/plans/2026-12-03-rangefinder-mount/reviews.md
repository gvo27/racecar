# Reviews of the rangefinder seat and latch (2026-12-03)

Records of the agent reviews of feature `rf-integration`. Each finding has its result: fixed (commit), rejected (reason) or owner question (README, "Open questions (owner)").

## Skill simplify (4 agents: reuse, simplification, efficiency, altitude), diff 63ba13f..ac57938
| Finding | Result |
| --- | --- |
| Hex across-corners radius in 4 places | Fixed (ac57938): `components.hex_corner_r`, `ThroughBolt.head_r` and `nut_r` |
| `ThroughBolt.length` copies `StudLock.length` | Fixed (ac57938): `components._store_length` |
| Box intersect written 5 times | Fixed (ac57938): `frame_gates.box_cut`, used by `seat_parts`, `latch_measures`, `_legs_box` |
| Latch hole filter copies `vertical_holes` | Fixed (ac57938) |
| Tab checks copied in MECH-SEAT and MECH-LATCH | Fixed (ac57938): `_tab_findings` |
| `remove_seat` checks the volumes twice | Fixed (ac57938): one check before the early return |
| `cli` registers the frame gates through the import inside `rangefinder_gates` | Fixed (ac57938): `cli.GATE_MODULES`, `gates.REGISTRY` |
| `_anchor_holes` hides every hole past the chassis face | Fixed (ac57938): MECH-LATCH requires that only the latch holes are there (new bad case) |
| `FIXED` label prefixes: a part role flag would be deeper | Rejected: a refactor of `removal_path` outside this diff; a comment explains the prefixes |
| Seat as a separate part instead of cuts in MECH-ANCHOR | Rejected: the owner asked for the tabs printed on the front anchor (one print) |
| Derived fields in `SeatLayout` and `LatchLayout` | Rejected: computed once, no drift in use |
| Repeated booleans, `by_label`, `resolve` in the view | Rejected: small next to the 10 min test suite |
| Nut + 2 pitches rule in code | Rejected: the stud lock has the same rule in code |
| `_err` partials, private helper names | Rejected: style only |

## Skill code-review (medium), 63ba13f..ac57938
| Finding | Result |
| --- | --- |
| README links the rangefinder view, file not committed | Fixed (5799b4f): `make views` |
| MECH-RANGE canal cases do not run MECH-LATCH | Fixed (5799b4f) |
| `header_x0` has no range case | Fixed (5799b4f): MECH-LOCK, MECH-SEAT, MECH-LATCH |
| `rf_end` other than front gives a seat on the wrong side | Fixed (5799b4f): `GateError`, test |
| Make target regex (digits, several names, empty set) | Fixed (5799b4f) |
| Latch flanges and bolt heads not in the finger room check | Rejected: MECH-LOCK checks the hand zone against every part except the deck (`frame_gates.py`, `others`) |
| `_cyl` samples the UV midpoint of a trimmed face | Rejected: on one cylinder face the normal points toward the axis everywhere or away from it everywhere |

## Agent mech-reviewer, 63ba13f..ac57938
| Finding | Result |
| --- | --- |
| Latch docstring says print upside down (worst, 271 mm2 overhang) | Fixed (5799b4f): rear (x0) face; README print orientation |
| Front anchor has no print orientation (4052 mm2 shelf top down) | Owner question: README proposes a ±Y end face (165 mm2) |
| Flange strain 5 % to close 0.3 mm (limit 2 %) | Fixed (5799b4f): strain check in MECH-LATCH, preload 0.1 mm (1.7 %); owner question for the value |
| Cable exit and connector at the header | Owner question |
| Beam meets the floor at about 1.5 m | Owner question |
| Round canal end against the tab corners | Owner question (measurement) |
| `header_x0` and `header_x1` as two ranges | Fixed (5799b4f): `header_x0` + `header_t` |
| Extension width not checked by MECH-ANCHOR | Fixed (5799b4f): check and bad case |
| Missing seat bad cases (fillet, forward play, height, lip) | Fixed (5799b4f): on the geometry |
| `header_x0` range case not committed | Fixed (5799b4f) |
| Nut without anti-rotation and washer | Owner question (owner choice: no washer) |
| Facts test compares typed numbers | Kept: the datasheet page is the source, the test catches typing changes |
| Gate tolerances 1.0 and 0.5 without comment | Fixed (5799b4f) |

## Feature evaluator, rf-integration round 1
| Finding | Result |
| --- | --- |
| No stored review records | Fixed: this file |
| No tab label in the view | Fixed: tab dimension and test assertion |
| Old next step in progress.md | Fixed |
