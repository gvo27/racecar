# Plan: frame rev3 for the TT-02

Status: active (2026-12-01). The owner must approve the feature list before the first feature starts.

## Files
- `features.json`: the scope and the status of each feature (the owner of the status).
- `progress.md`: the current state and the session log. Read it first.
- Inputs: `mechanical/reference/tt02_anchor_owner.stl` (owner anchor), `docs/datasheets/DS-15871-Slamtec_Mapper_Pro.pdf` (lidar, rev 1.1).

## Goal
A one-piece deck on a pair of owner-designed anchors carries the power board, the Pi 5 and the lidar. The deck releases by hand. Each requirement has a check on the geometry, and a check set can change with the fasteners, the sensor or the chassis.

## Scope
- In: the anchor pair, the deck, the M4 lock, the lidar mount, cable holes, hole labels, modular checks, test coupons.
- Out: the snap anchor and the motor-plate mount of rev2, and the camera block (the owner did not ask for it, and no camera is chosen). `docs/archive/mechanical/` stays as it is. Its board and Pi mounts are the base.

## Measured inputs
Anchor (mesh measurement, 2026-12-01). The mesh is watertight. In the STL frame, the shelf top is Z = 0 and the chassis face is Y = 0:
- Shelf 80 x 30 x 4 mm. Two legs, each 14 mm wide and 4 mm thick, go down to 16 mm below the shelf top. There is no gusset.
- Two 5.0 mm chassis holes, 66.0 mm apart, 9.0 mm below the shelf top. The shelf has no holes for the deck.
- The part is symmetric. The mirrored anchor is the same part, turned 180 degrees about Z.

Owner statements (2026-12-01): the anchor is printed, and it mounts to the chassis with 4 mm bolts and nuts. Parts on top of the shelf do not touch the chassis. This covers only the space above the shelf, not a bolt head below it.

Lidar (datasheet pages 8, 9 and 13). The owner chose the official values over the 4 mm hole measurement (2026-12-01):
- Body 56.99 x 56.99 mm, total height 74.90 mm. The optical window is the full band from 43.40 to 74.90 mm above the seat.
- Two ear holes: 3.20 mm (M3), 90 degree countersink to 6.7 mm, 67.11 mm between centers.
- The front is +X, so the ears point left and right. Ethernet and 5V DC are on an ear side. The right side is an inference from figure 2-5 and the owner picture. The owner must confirm it.
- The datasheet gives no weight.

## Design
| Topic | Choice | Reason |
| --- | --- | --- |
| Anchor pair | Chassis faces at X = +134 and -134 mm (268 mm end to end), shelves point to the center, centered on Y = 0 | Owner. The shelf inner edges are at X = +104 and -104 mm |
| Anchor change | Keep the owner geometry. Add only the lock holes and a feature that stops the bolt head from turning | The anchor has a passed fit. A changed anchor needs a new coupon and a new fit |
| Deck | One piece, start length 248 mm, 4 mm thick. Maximum half width 40 mm over the shelves. Wider center, inside the vehicle footprint | The overlap is 20 mm on each shelf. The bed limit is 250 mm. A 244 mm deck left only 9 mm in total for the three gaps between the nuts, the board and the lidar |
| Lock | **4 x M4**, two on each anchor, with a wing nut and a washer. The bolt points up | See the next section |
| Lidar | Directly on the deck top, no riser, two M3 screws. Start position: in front of the power board | This is the lowest seat without a cutout in the deck. All other parts, with cables, stay below 43.40 mm above the seat |
| Boards | rev2 mounts. The positions move to make room for the lidar | Estimated tops above the deck: power board 35.6 mm, Pi 26.6 mm (`assumed` part heights) |

### Two or four fasteners
Use four. With one bolt on each anchor, only clamp friction stops the deck from rocking about the line between the two bolts. If one nut comes loose, that end is free. Two bolts on each anchor, far apart in Y, hold yaw and roll with the joint geometry, and one loose nut does not free an end. This is an engineering judgment. No load or vibration test supports it.

Four bolts do not prevent loosening. A plain wing nut has no locking feature, and printed plastic creeps under the clamp load. The base design is the owner choice (plain washer and wing nut). Check the nuts by hand before each drive, and mark them to make movement visible. The coupon test includes a drive. If a nut moves, use a wing nut with a nylon insert: it still turns by hand, but with more torque.

### Known risks in the layout
- The power board (140 mm) and the lidar (57 mm) are in line. With bolts at X = +113 and -113 mm, the turning circles of the wing nuts (20 mm diameter, DIN 315 M4) leave 206 mm for 197 mm of parts. The longer deck permits bolts nearer the ends. `MECH-LOCK` must prove the room for the nut and the fingers.
- The shelf is a 4 mm cantilever without a gusset. The weight of the lidar is not known. Weigh the parts before the fit test. No check here proves the strength.
- The repo has body posts 66 mm apart (`assumed`), the same as the anchor holes. Their modelled positions go through the shelves. The owner must confirm that the posts are removed. Do not delete the posts from the model only to pass a check.
- The height of the shelf above the ground and above the battery is not known.

## Check framework
Upstream review (2026-12-01, primary repos):

| Candidate | License | Evidence | Decision |
| --- | --- | --- | --- |
| [CADCLAW](https://github.com/sunnyday-technologies/CADCLAW/tree/v0.11.0) v0.11.0 (`4dc281c`) | MIT | `cadclaw/gate_registry.py`, `cadclaw/findings.py`. One active author. Needs `cadquery-ocp` and `vtk`, but the CAD image uses the `novtk` build | Use the structure, not the package: gate registry, result states, list of what was not checked. Keep the MIT notice if code is copied |
| [PartCAD PR 731](https://github.com/partcad/partcad/pull/731) | Apache-2.0 | Merged 2026-10-04. Active project. The title and the search result were read, not the code | Idea only: the same validation path for each part |
| [bd_warehouse](https://github.com/gumyr/bd_warehouse) 0.4.0 | Apache-2.0 | Already pinned. It has the M4 hex screw, nut and washers. It has no wing nut | Use it for standard parts. Make an envelope for the wing nut |
| [gusset](https://github.com/frk2/gusset) | GPL-3.0 | One active author. Full desktop application | Reject: license, scope |
| [ai-first-cad](https://github.com/TheRealBillyB/ai-first-cad) | AGPL-3.0 | 2 or more authors, first releases in 2026 | Reject: license |
| [parametric-enclosure](https://github.com/vamsigudipati/parametric-enclosure) | MIT | One author, no release | Idea only: test against a separate calculation. It reports an STL tolerance problem in build123d. Test that at our pin |

Structure (extends the current `checks.py`, no new dependency):
- A **gate** is one registered check with an id, the roles that it needs (for example `fastener.deck_lock`, `sensor.lidar`, `chassis`), and a function that returns `Finding` objects.
- A **component** is a set of facts and a function that makes its `ref_` solids. Each role has one contract.
- A **profile** (TOML) selects the component of each role and the gates. A change from M4 to another size, to another sensor or to another chassis changes the profile and the component, not the gate code.
- Each gate reports `pass`, `fail`, `error`, `not_applicable` or `not_checked`. An unknown gate, a missing role or an empty selection is an error. A missing measurement gives `not_checked`, never `pass`. The report lists these gates, and `make mech-release` refuses a model that has one.
- Each gate has a good case and at least one bad case that must fail. Expected values come from a fact file, the STL, the board file or a hand calculation, not from the layout code of the model.

| Gate | Geometry that it checks |
| --- | --- |
| `MECH-MATE` | Each bolt axis is coaxial through the shelf, the deck, the washer and the nut. The faces touch, and the hole sizes match the fastener |
| `MECH-LOCK` | Thread through the full nut, head bearing, head cannot turn, wing nut sweep, finger room, washer fully on the deck |
| `MECH-CONT` | Each printed part is one solid. Each payload has a path of touching parts and fasteners to the chassis |
| `MECH-ANCHOR` | The anchor without the approved additions is equal to the owner STL. The pair is 268 mm end to end and centered, and its width is 80 mm |
| `MECH-FOV` | No part or cable envelope is in the 360 degree optical band. The lidar is the highest part |
| `MECH-CABLE` | The complete connector envelope goes through the hole, at an allowed angle. The hole is open through the deck, and the plug area beside the lidar is free |
| `MECH-TEXT` | Each group of holes has a label. Its value comes from the real hole, and the text solid is readable (stroke width, depth) and on the part |
| `MECH-PATH` | Swept volumes: the deck goes on and off, and the battery comes out |
| `MECH-FOOT` | The deck is inside the vehicle footprint and the overlap width limit, and clear of the tyre envelopes |
| `MECH-RANGE` | The fit gates pass at both ends of each `assumed` range (worst case) |

The existing gates stay: solid, wall, interference, bed, mesh and STEP. The checks work on nominal geometry. They do not prove strength, vibration life or a fit on the car.

## Open inputs (owner)
1. Approval of `features.json`, with four M4 fasteners.
2. Battery swap: does the deck stay on the car, or does it come off (four wing nuts)? The plan reads the request as "the deck stays on". Then the pack needs room to lift and to slide out. Measure from the ground: the center of the front and rear anchor bolt holes, the battery top, the holder top, and the lift that the pack needs.
3. Are the four body posts removed? Is there free space below each shelf for a bolt head (about 3 mm, plus the feature that stops it from turning)?
4. The vehicle width over the tyres, the tyre height at full suspension travel, and the room for the steered front tyres.
5. The list of cables that go through the deck, and the largest size of each plug. Starting list from the repo docs: USB-A (lidar power), USB-C (Pi and ESP32 power), JST-XH 3-pin (ESC and servo), T-plug (battery). Is Ethernet to the lidar used?
6. The wing nut: size over the wings, and height. DIN 315 M4 starts as `assumed` (20 mm and 10.5 mm maximum). The values come from [a table that cites the 1998 edition](https://www.fasten.it/en/norms/norm/din_315) and [a supplier sheet](https://www.jcfasteners.com/wp-content/uploads/DIN-315-Wing-Nut-B6C46-SS316.pdf), not from the standard.
7. The side of the lidar with the Ethernet and 5V DC ports when the arrow points forward, and its weight.

Inputs 2 to 7 do not block the first two features. A missing value stays `assumed` with a range, or its gate reports `not_checked`.

## Steps
1. Modular gates and profiles. Feature `gate-framework`.
2. Components and facts. Feature `components`.
3. Anchor pair. Feature `anchor-pair`.
4. Deck and lock. Feature `deck-lock`.
5. Boards and lidar. Feature `payload-lidar`.
6. Cable holes. Feature `cable-holes`.
7. Hole labels. Feature `hole-labels`.
8. Vehicle fit, battery swap and ranges. Feature `vehicle-fit`.
9. Coupons, then the full print and the fit test by the owner. Feature `owner-fit`.

Before a full print: print a hole gauge, one anchor end with its lock, and a deck strip. Record each result as a P-NNN finding. A full print needs passed coupons.

## Verification
- For each feature: the failing test first, then `make mech-test`, `make mech-check MODEL=<model>`, `make checks` and `make context`. Look at the pictures, then use the review of skill `mech-design` and the agent `feature-evaluator`.
- `features.json` holds the exact steps. Only an owner result can make `owner-fit` pass.
