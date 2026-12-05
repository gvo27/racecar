# Plan: frame rev3 for the TT-02

Paths moved on 2026-12-05 (plan `docs/plans/2026-12-05-mech-design-folders.md`): `mechanical/views/` is now `mechanical/src/frame_rev3/views/`, `mechanical/src/rccar_mech/models/{frame_rev3,lock_coupon,lock_joint}.py` and `mechanical/config/{frame_rev3,lock_coupon,lock_joint}.toml` are now in `mechanical/src/frame_rev3/` (`config/` for the design files), and the frame_rev3 tests (`test_frame_rev3_*`, `test_rangefinder_{seat,shelf,latch,view}`, `test_lock_coupon`) are in `mechanical/src/frame_rev3/tests/`. The evidence below keeps the old paths.

Status: active (2026-12-01). The owner approved the feature list and authorized the implementation on 2026-12-01. The implementation goes on a separate PR into `mech-frame-rev3`.

## Files
- `features.json`: the scope and the status of each feature (the owner of the status).
- `progress.md`: the current state and the session log. Read it first.
- Inputs: `mechanical/reference/tt02_anchor_owner.stl` (owner anchor), `docs/datasheets/DS-15871-Slamtec_Mapper_Pro.pdf` (lidar, rev 1.1).

## Goal
A one-piece deck on a pair of owner-designed anchors carries the power board, the Pi 5 and the lidar. The deck comes off by hand for maintenance, changes and new sensors. Each requirement has a check on the geometry, and a check set can change with the fasteners, the sensor or the chassis.

## Scope
- In: the anchor pair, the deck, the M4 lock, the lidar mount, cable holes, hole labels, modular checks, test coupons.
- Out: the battery and its swap. The owner cut the tub for a side exit and uses a separate holder.
- Out: the snap anchor and the motor-plate mount of rev2.
- Out: the camera block. The owner did not ask for it, and no camera is chosen.
- Later: the LIDAR-Lite v4 rangefinder mount. It has a separate plan after the rev3 deck changes (issue #35). `docs/archive/mechanical/` stays as it is. Its board and Pi mounts are the base.

## Measured inputs
Anchor (mesh measurement, 2026-12-01). The mesh is watertight. In the STL frame, the shelf top is Z = 0 and the chassis face is Y = 0:
- Shelf 80 x 30 x 4 mm. Two legs, each 14 mm wide and 4 mm thick, go down to 16 mm below the shelf top. There is no gusset.
- Two 5.0 mm chassis holes, 66.0 mm apart, 9.0 mm below the shelf top. The shelf has no holes for the deck.
- The part is symmetric. The mirrored anchor is the same part, turned 180 degrees about Z.

Owner statements (2026-12-01):
- The anchor is printed, and it mounts to the chassis with 4 mm bolts and nuts. Parts on top of the shelf do not touch the chassis.
- Below each shelf, the space is free at more than 10 mm from the edge, in the length direction. A bolt head needs more margin around it for a standard wrench. The plan reads "the edge" as the outer edge at the chassis face. The owner checks this on the coupon.
- The tyres, the suspension and the steering do not touch a deck that rests on the shelves. A deck that is not wider than the shelf (80 mm) needs no tyre measurement.
- The battery slides out of a cut in the side of the tub. It is out of scope.
- The cable holes are for the wires down to the servo, the DC motor, a future shaft encoder, and similar parts. Lidar Ethernet goes to the Pi on the deck and needs no hole.
- Wing nut: a part that a consumer hardware store sells, with room for the fingers to turn it.
- Extend the deck as necessary, but keep it inside the vehicle footprint in the top view. The center (away from the anchors) can be wider than the anchors.
- Cable holes: 2 or 3 holes for the most common header (JST), along the center line, clear of the other holes and slots, and not near an edge (a cable goes around an edge). One central hole near the Pi and the power board for a USB-A plug and an Ethernet plug.
- Use the wheel lug nut method with store parts. A loose upward bolt falls out when the deck goes on, and a rigid deck must not need four bolts at the same time.
- Assume that the lidar cables point to the center of mass of the car.

Lidar (datasheet pages 8, 9 and 13). The owner chose the official values over the 4 mm hole measurement (2026-12-01):
- Body 56.99 x 56.99 mm, total height 74.90 mm. The optical window is the full band from 43.40 to 74.90 mm above the seat.
- Two ear holes: 3.20 mm (M3), 90 degree countersink to 6.7 mm, 67.11 mm between centers.
- With the arrow to the front, the ears point left and right. Ethernet and 5V DC are on an ear side (inference from figure 2-5 and the owner picture). The owner rule "cables point to the center" then turns the lidar 90 degrees about Z. The ears lie along X, and the arrow points to a side. The scan frame then has a 90 degree yaw. A change to the URDF or the `laser` frame is an interface change (skill `interface-change`), outside this plan.
- The datasheet gives no weight. A retailer gives about 500 g (not verified), and about 77 mm over the ears.

## Design
| Topic | Choice | Reason |
| --- | --- | --- |
| Anchor pair | Chassis faces at X = +134 and -134 mm (268 mm end to end), shelves point to the center, centered on Y = 0 | Owner. The shelf inner edges are at X = +104 and -104 mm |
| Anchor change | Keep the owner geometry. Add only the lock holes. No feature to stop the head from turning: the stud nut holds the bolt | The anchor has a passed fit. A changed anchor needs a new coupon and a new fit. A head pocket would leave less than `min_wall` of the 4 mm shelf |
| Lock hole position | Each hole is more than 10 mm from the outer shelf edge, plus half the wrench head width, plus margin. Start: X = +113 and -113 mm | Owner: free space below the shelf. The wrench is necessary only to install the studs. Its width is `assumed` until the owner measures it |
| Deck | One piece. The thickness clears the stud nut pockets with `min_wall`. Half width 40 mm or less above the anchors and the tyres. The center between the wheels is wider, inside the footprint. Length: as the layout needs, up to 268 mm (the outer anchor ends) | Owner: extend as necessary, inside the top-view footprint. Up to 268 mm, the deck stays above the anchors. `MECH-BED` checks the part on the bed, also turned |
| Removal | Remove the four wing nuts and washers, then lift the deck. The studs stay in the anchors. The cables have connectors above or below the deck | Maintenance, changes and new sensors |
| Lock | **4 x M4** (owner approved), two on each anchor. Each is a fixed stud with a wing nut and a washer, as on a wheel. Wing nut: a store part. The design envelope is DIN 315 M4 maximum (20 mm over the wings, 10.5 mm high, `assumed`) plus 10 mm finger room (`assumed`) | See the next two sections. The owner measures the bought nut before the coupons |
| Lidar | Directly on the deck top, no riser, two M3 screws. Start position: in front of the power board. Ears along X, ports to the center | This is the lowest seat without a cutout in the deck. All other parts, with cables, stay below 43.40 mm above the seat |
| Boards | Power board across the car behind the lidar (8 mm standoffs, M3 inserts). Pi 5 beside the lidar on the left, ports to the rear (6 mm standoffs, M2.5 pilots). Deck middle half width 90 mm | In line (lidar, board, Pi) the parts leave about 8 mm in total between them, so no cable hole fits on the center line. Beside the lidar, the Pi leaves a gap on the center line for the cable holes. The deck middle is then close to the `assumed` footprint (half width 93 mm) |

### Two or four fasteners
Use four. With one bolt on each anchor, only clamp friction stops the deck from rocking about the line between the two bolts. If one nut comes loose, that end is free. Two bolts on each anchor, far apart in Y, hold yaw and roll with the joint geometry, and one loose nut does not free an end. This is an engineering judgment. No load or vibration test supports it.

Four bolts do not prevent loosening. A plain wing nut has no locking feature, and printed plastic creeps under the clamp load. The base design is the owner choice (plain washer and wing nut). Check the nuts by hand before each drive, and mark them to make movement visible. The coupon test includes a drive. If a nut moves, use a wing nut with a nylon insert: it still turns by hand, but with more torque.

### Lug nut method
A wheel has fixed studs. The wheel goes onto all the studs at the same time, then the lug nuts go on. Rev3 does the same with store parts:
1. Stud: an M4 hex bolt goes up through the shelf. A flat washer and an M4 hex nut on the shelf top hold it. Tighten this nut one time with a wrench on the head below the shelf. The bolt then cannot fall out or turn. A nylon-insert nut (about 5 mm high) does not fit the 4.5 mm pocket of the 6.5 mm deck: it needs a deeper pocket and a thicker deck first.
2. Deck holes: clearance holes, never threads. A round pocket under each hole clears the stud nut and its washer, and it also locates the deck on the studs. Round holes at the front anchor, and slots along X at the rear anchor. The slots absorb the tolerance of the 268 mm anchor span.
3. Fit: put the deck down onto the four studs at the same time. Install a washer and a wing nut on each stud. Turn them all by hand until they touch, then tighten them in a cross pattern. No stud must be fastened while it hangs upside down, and the deck does not bend to reach a hole.
4. Removal: remove the wing nuts and washers, then lift the deck. The studs stay.

The bolt length comes from the stack: shelf, deck boss, washer and full wing nut height. Use a store length (for example 20, 25 or 30 mm). `components` calculates it from the facts.

### Known risks in the layout
- The power board (140 mm) and the lidar are in line. With bolts at X = +113 and -113 mm, the turning circles of the wing nuts (20 mm diameter) leave 206 mm between them. The lidar body (57 mm) and the board need 197 mm. With the ears along X (about 77 mm), they need about 217 mm. The ears are on Y = 0, between the nut pairs. Thus an ear can go past a nut circle, but the body cannot. The 10 mm finger room makes this smaller. `MECH-LOCK` and `MECH-FOV` must prove the layout. A longer deck does not add room between the nut pairs. The free zone below the shelf limits the outer bolt position to X = 124 mm minus half the wrench. Only parts narrower than the gap between the two nuts of a pair (Y = 0 zone) can go past the bolts. If it does not fit, the other option is the ears across the car, with the cable bent to the center.
- The bolt must be far enough from the chassis face for the wrench, and far enough out for the nut room on top. These limits act in opposite directions. The wrench is necessary only one time, at the stud installation.
- A wing nut that turns the stud when it loosens can also loosen the stud nut. The stud nut torque is much larger than the hand torque on a wing nut, but no test proves it. Mark the stud nuts too.
- The deck pocket over the stud nut (M4 nut: 7 mm across the flats, 3.2 mm high) needs a thicker boss. The 4 mm deck alone leaves less than `min_wall` above the pocket.
- The shelf is a 4 mm cantilever without a gusset. The weight of the lidar is not known. Weigh the parts before the fit test. No check here proves the strength.
- The repo has body posts 66 mm apart (`assumed`), the same as the anchor holes. Their modelled positions go through the shelves. The owner statement about the free space below the shelf replaces the posts in the anchor zone. Record this in the chassis facts with its source. Do not remove the posts from the model only to pass a check.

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
- A **gate** is one registered check with an id, the roles that it needs (for example `lock.deck`, `sensor.lidar`, `chassis`), and a function that returns `Finding` objects.
- A **component** is a set of facts and a function that makes its `ref_` solids. Each role has one contract.
- A **profile** (TOML) selects the component of each role and the gates. A change from M4 to another size, to another sensor or to another chassis changes the profile and the component, not the gate code.
- Each gate reports `pass`, `fail`, `error`, `not_applicable` or `not_checked`. An unknown gate, a missing role or an empty selection is an error. A missing measurement gives `not_checked`, never `pass`. The report lists these gates, and `make mech-release` refuses a model that has one.
- Each gate has a good case and at least one bad case that must fail. Expected values come from a fact file, the STL, the board file or a hand calculation, not from the layout code of the model.

| Gate | Geometry that it checks |
| --- | --- |
| `MECH-MATE` | Each bolt axis is coaxial through the shelf, the deck, the washer and the nut. The faces touch, and the hole sizes match the fastener |
| `MECH-LOCK` | Stud stack (head, shelf, washer, stud nut), thread through the full wing nut, pocket clear of the stud nut and washer, wall above the pocket, wrench room around the head below the shelf, head zone more than 10 mm from the outer edge, wing nut sweep, finger room, washer fully on the deck |
| `MECH-CONT` | Each printed part is one solid. Each payload has a path of touching parts and fasteners to the chassis |
| `MECH-ANCHOR` | The anchor without the approved additions is equal to the owner STL. The pair is 268 mm end to end and centered, and its width is 80 mm |
| `MECH-FOV` | No part or cable envelope is in the 360 degree optical band. The lidar is the highest part |
| `MECH-CABLE` | The complete connector envelope goes through the hole, at an allowed angle. The hole is open through the deck, and the plug area on the lidar side to the center is free |
| `MECH-TEXT` | Each group of holes has a label. Its value comes from the real hole, and the text solid is readable (stroke width, depth) and on the part |
| `MECH-PATH` | Swept volume: the deck goes straight down onto the four studs and lifts off, with no part in the path. The slots take the full span tolerance |
| `MECH-FOOT` | In the top view, the deck and each payload part are inside the vehicle footprint, 80 mm wide or less above the anchors, and clear of the tyre envelopes (front tyres with the steer margin) |
| `MECH-RANGE` | The fit gates pass at both ends of each `assumed` range, one value at a time (not two values at their ends together) |

The existing gates stay: solid, wall, interference, bed, mesh and STEP. The checks work on nominal geometry. They do not prove strength, vibration life or a fit on the car.

## Open inputs (owner)
The owner answered seven inputs on 2026-12-01. See "Owner statements".

Still open. None of them blocks `gate-framework` or `components`. A missing value stays `assumed`, or its gate reports `not_checked`:
1. Authorization to start the implementation.
2. The JST series and pin count of the cable holes. The plan starts with JST XH 4-pin (`assumed`), the largest common header of the servo, motor and encoder wires. Does the battery lead to the power board go through the deck?
3. The bought wing nut: size over the wings and height. The width of the wrench head for the M4 bolt head (7 mm). The stud nut and the bolt lengths in the store.
4. The lidar weight, and the port side (confirm at the fit).

## Open after review (2026-12-02, mech-reviewer)
The gates pass, but these physical points need an owner decision before a print:
1. Done (owner 2026-12-02: add washers, check their radial clearance). The wing-nut washer is an M5 fender washer (ISO 7093 M5, OD 15, 0.65 mm play on the M4 bolt): an M4 fender washer (OD 12) still lay over the pocket. The stud washer is a small DIN 433 M4 washer (OD 8), so that the nut sets the pocket size. MECH-LOCK checks the bearing ring on solid deck through the full thickness and the edge margin, both at the worst washer play.
2. Done (owner 2026-12-02). A washer under each bolt head (ISO 7089) and a washer on each anchor-to-chassis bolt. Tighten the stud nut snug only. MECH-LOCK checks that each washer lies on its face with a 2 mm margin. The chassis bolt washers need the shelf higher by the minimum for the 2 mm margin: profile chassis `tt02_extended_anchors`. Owner 2026-12-03: a small DIN 433 M4 washer (8 mm) on the front and the rear anchor, so the raise is 1.0 mm, with no -Z growth (feature `anchor-washer-din433`, labeled image `mechanical/src/frame_rev3/views/frame_rev3_anchor_washer_iso.png`). The unmodified anchor stays available (`tt02_owner_anchors`, and `mechanical/reference/tt02_anchor_owner.step`).
3. The rear holes have play along X only. An anchor can sit about 0.5 mm off in Y or turn on its 5 mm chassis holes. Options: oval rear holes, or the ISO 273 coarse clearance (4.8 mm). Then add a Y and a yaw case to MECH-PATH.
4. Print: the pocket ceilings are bridges with a hole (rear about 12 x 10 mm). The deck is 248 mm on a 250 mm bed (no brim). Confirm the usable bed area, or print on the diagonal.
5. The lidar base may have fins underneath (datasheet page 13): a flat seat can close them.
6. The anchor legs carry the deck load in bending at the shelf corner, across the print layers. Make a drop test with the coupon.

## Steps
1. Modular gates and profiles. Feature `gate-framework`.
2. Components and facts. Feature `components`.
3. Anchor pair. Feature `anchor-pair`.
4. Deck and lock. Feature `deck-lock`.
5. Boards and lidar. Feature `payload-lidar`.
6. Cable holes. Feature `cable-holes`.
7. Hole labels. Feature `hole-labels`.
8. Vehicle fit, deck removal and ranges. Feature `vehicle-fit`.
9. Coupons, then the full print and the fit test by the owner. Feature `owner-fit`.

Before a full print: print a hole gauge, one anchor end with its lock, and a deck strip. Record each result as a P-NNN finding. A full print needs passed coupons.

## Verification
- For each feature: the failing test first, then `make mech-test`, `make mech-check MODEL=<model>`, `make checks` and `make context`. Look at the pictures, then use the review of skill `mech-design` and the agent `feature-evaluator`.
- `features.json` holds the exact steps. Only an owner result can make `owner-fit` pass.
