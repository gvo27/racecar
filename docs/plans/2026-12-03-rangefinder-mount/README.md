# Plan: rangefinder seat and latch on the front anchor (issue #35)

Paths moved on 2026-12-05 (plan `docs/plans/2026-12-05-mech-design-folders.md`): `mechanical/views/` is now `mechanical/src/frame_rev3/views/`, `mechanical/src/rccar_mech/models/{frame_rev3,lock_coupon,lock_joint}.py` and `mechanical/config/{frame_rev3,lock_coupon,lock_joint}.toml` are now in `mechanical/src/frame_rev3/` (`config/` for the design files), and the frame_rev3 tests (`test_frame_rev3_*`, `test_rangefinder_{seat,shelf,latch,view}`, `test_lock_coupon`) are in `mechanical/src/frame_rev3/tests/`. The evidence below keeps the old paths.

Status: active

## Files
- `features.json`: the scope and the status of each feature (the owner of the status).
- `progress.md`: the current state and the session log.
- `reviews.md`: the agent review findings and their results.
- Approved plan with the owner answers of 2026-12-03: [`../2026-12-03-washer-rangefinder.md`](../2026-12-03-washer-rangefinder.md).

## Goal
The front anchor of frame rev3 extends forward by the minimum for a rangefinder shelf. The rangefinder sits on it, held by tabs in its cable-tie canals, a rear stop, a low front lip and a bolted latch. Gates prove each fit with the facts, and a labeled iso image shows the values for the owner check.

## Scope
- In: the front anchor (shelf extension, bottom-canal tab, rear stop, front lip, latch bolt holes), a new latch part, the rangefinder and the latch bolt facts and components, new gates, reusable test suites, labeled view.
- Out: the rear anchor (only the washer change of `anchor-washer-din433`), the deck, the payload, the cable route of the rangefinder, the firmware.

## Facts from the datasheet figure (page 1, scaled, `assumed` until the owner measures)
The vector drawing of page 1 gives 3.092 pt/mm in the side view (check: 44.98 and 21.2 mm) and 2.4906 pt/mm in the lens-face view (check: 24.03 and 10.6 mm).
- The lenses look out of the 52.17 x 24.03 face. The 21.2 mm "height" is the depth along the beam (car X).
- The 10-hole header is a PCB tab: 7.21 mm out of one end of the body, 1.60 mm thick, 10.6 mm high, centered in Z. Its faces are 5.51 and 7.11 mm in front of the back face.
- The cable-tie canal on the top and the bottom face is open at the lens face and ends round at about 11.45 mm behind it. Cross-section: about 6.7 mm wide at the face, 2.44 mm at the bottom, 3.7 mm deep.
- Lens diameter 18 (bottom 3.0 mm above the base), aperture 14.9 (bottom 4.57 mm above the base).

## Steps
1. Facts and components (`[rangefinder_body]`, `[rangefinder_fit]`, `[latch_bolt]`). Feature `rf-facts`.
2. Front shelf extension, minimum length, footprint unchanged in Y and Z, rear anchor untouched. Feature `front-shelf`.
3. Seat: bottom-canal tab, rear stop, front lip, beam cone. Feature `rf-seat`.
4. Latch: bridge in front of the header (2 to 4 mm), top-canal tab, M3 through-bolts with a nut under the shelf. Feature `rf-latch`.
5. Labeled view, `make views`, reviews, PR status. Feature `rf-integration`.

## Verification
- `make mech-test` (the suites in `mechanical/tests/suites/`), `make mech-check MODEL=frame_rev3` with MECH-SEAT, MECH-LATCH and MECH-BEAM, `make checks`, CI.
- Not verified by the checks: the print fit of the tabs in the real canal, the clamp force, the real header position, vibration.

## Print orientation (proposal, owner to confirm)
MECH-BED checks only the bed size. The mech-reviewer measured the downward overhang area on the STL files (2026-12-03):
- Latch: on its rear (x0) face, 22 mm2 of overhang. Upside down gives 271 mm2, upright gives 504 mm2. On the rear face the flange bending and the leg tension run along the layers.
- Front anchor: on a car ±Y end face (the leg end faces), 165 mm2. With the shelf top on the bed it gives 4052 mm2, because the tab, the stop and the lip stand on that face. The rear anchor prints shelf top down as before.

## Open questions (owner)
- The header tab position and the canal (length, section, the round end) are scaled from the figure. A round canal end can meet the tab corners about 0.4 mm before the square end of the model.
- Cable exit and connector at the 10-pin header: 3 mm of room in front (the latch) and about 4.8 mm behind (the finger room of the left wing nut). No cable envelope is in the model yet.
- The beam meets the floor at about 1.5 m (lens center about 73 mm above the floor with the assumed shelf height, half divergence 2.385 degrees). Accept, or tilt the seat by about 2.4 degrees.
- The latch nut has no anti-rotation feature and no washer (owner choice): two 5.5 mm wrenches to remove the rangefinder; the nut bears on the print.
- Preload: 0.1 mm gap under the flanges (strain 1.7 %, limit 2 %). The clamp force depends on the print Z tolerance.
- The extension (21.7 mm) follows `[deck_lock]` `finger_room` and `wing_span` (estimates): 1 mm more finger room gives about 1 mm more extension.
