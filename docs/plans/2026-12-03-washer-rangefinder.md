# Plan: anchor-to-chassis washer (DIN 433) + rangefinder shelf and latch on the front anchor

Paths moved on 2026-12-05 (plan `docs/plans/2026-12-05-mech-design-folders.md`): `mechanical/views/` is now `mechanical/src/frame_rev3/views/`, `mechanical/src/rccar_mech/models/{frame_rev3,lock_coupon,lock_joint}.py` and `mechanical/config/{frame_rev3,lock_coupon,lock_joint}.toml` are now in `mechanical/src/frame_rev3/` (`config/` for the design files), and the frame_rev3 tests (`test_frame_rev3_*`, `test_rangefinder_{seat,shelf,latch,view}`, `test_lock_coupon`) are in `mechanical/src/frame_rev3/tests/`. The evidence below keeps the old paths.

Status: active

## Context
The owner asks for two changes (2026-12-03):
1. A small washer on each anchor-to-chassis bolt, with tests that prove the radial clearance. Expand in -Z only if absolutely necessary. Show a proposed iso image with labeled dimensions for owner verification.
2. Start issue #35: a seat and a latch for the rangefinder (datasheet: `docs/datasheets/LIDAR-Lite LED v4 Instructions_EN-US.pdf`, note `docs/datasheets/rangefinder_lidar_lite_v4.md`, sketch on issue #35) on a forward extension of the front anchor. The rear anchor stays untouched except the washer.

Owner answers (2026-12-03, planning session):
- Washer: DIN 433 M4 (8 mm OD). Minimum shelf raise = 4.0 + 2.0 - 5.0 = **1.0 mm** (+Z). No leg extension in -Z. The raise applies to both anchors (front and rear): both use the same chassis component.
- Forward retention: a 7.45 x 3.15 x 1.5 mm tab in the top canal (on the latch) **and** a low front lip below the lens apertures. Plus the owner's bottom-canal tab and rear stop on the anchor.
- Datasheet values, not the sketch 44.7: body 44.98 mm. The body is centered on the car axis (y = 0). The 10-pin header sticks out at one side.
- **The latch sits in front of the 10-pin header (+X), with 2 to 4 mm clearance** (target 3 mm). It does not straddle the header.
- The zone in front of the front anchor face is free, if the extension does not go far in -Z. There is room for a nut under the shelf: the latch uses through-bolts with a plain nut below and no washers (more compact).
- Tab: 7.45 (X, along the car) x 3.15 (Y) x 1.5 (Z), with an edge fillet along X. The anchor footprint does not change in Y or Z. The extension along +X is the minimum for the shelf.

The image attached to the request is the `lock_joint` render. The latch geometry comes from the issue #35 sketch (bridge, a flange with a hole on each side).

## Branches and PRs
- Washer change: branch `mech-frame-rev3-build` (PR #36). New feature `anchor-washer-din433` in `docs/plans/2026-11-30-mechanical-frame-rev3/features.json`.
- Rangefinder: new branch `mech-rangefinder-mount` from `mech-frame-rev3-build`. Draft PR with base `mech-frame-rev3-build` (retarget after #36 merges). New plan folder `docs/plans/2026-12-03-rangefinder-mount/` (README, features.json, progress.md). Closes #35 at the end.

## Geometry (car frame: X forward, Y left, Z up)
- Rangefinder lies with the lens face forward: Y 44.98 body (+7.19 header at one end, 52.17 overall), X depth 21.2, Z height 24.03. Body centered at y = 0. Canals (cable-tie channel, between the lenses) on the top and bottom faces, along X, at the body center.
- Front anchor shelf extension: same Y width (80) and same Z band (shelf thickness) as the shelf. Length = the minimum for: deck end (x = 124) + 2.0 margin, rear stop, 0.3 fit, depth 21.2, 0.3 fit, front lip. The gate computes it from the parts. Expected about 18 to 20 mm past the face at x = 134.
- On the extension (anchor print): a bottom-canal tab 7.45 x 3.15 x 1.5 with a fillet along X; a rear stop behind the sensor; a front lip with its top at least 0.5 mm below the lowest aperture edge ((24.03 - 14.9) / 2 = 4.57 mm above the seat).
- Latch (separate print): a bridge over the body from x = header front + 3 mm to the front of the body. Inner span 44.98 + 2 x 0.3. A top-canal tab 7.45 x 3.15 x 1.5. A flange on each side with an M3 through-bolt and a nut under the shelf, no washers. Clamping: a 0.3 mm gap under each flange when the ceiling touches the body, so the bolts preload the sensor.

## New facts (`mechanical/config/hardware.toml`)
- `[rangefinder_body]` (datasheet page 1, confirmed): 52.17, 44.98, 24.03, 21.2, 14.9 aperture, 18 lens, 21.35 lens pitch, 10.6 header, 4.77 deg divergence, 14.6 g.
- `[rangefinder_fit]` (assumed, owner measures): the header X extent and Z extent, scaled from the vector drawing of PDF page 1 (one-off `uvx pymupdf==1.25.5` probe under `build/probe/`). Canal width and depth (width >= 3.6 for the 3.6 mm tie, depth >= tab 1.5 + 0.2). The source line says "scaled from the datasheet figure".
- `[latch_bolt]`: M3 hex bolt ISO 4017 and ISO 4032 M3 nut, no washers (bd_warehouse), store lengths. Owner statement 2026-12-03 for the space below the shelf.
- `[anchor_bolts]`: `washer = "din433"` with d1/d2/h like `[deck_lock]` (4.3 / 8.0 / 0.5).
- Name rule (`.claude/rules/rangefinder.md`): code and facts use "rangefinder", not the model name.

## Modular test suites (TDD: tests first, each feature)
New package `mechanical/tests/suites/` with reusable base classes. Their names do not start with `Test`, so pytest collects only the bound subclasses. Each suite takes a fixture `subject` (assembly, components, cfg). A future rev reuses a suite with one subclass.
- `suites/washer_clearance.py` (bound to both the front and the rear anchor) `WasherClearanceSuite`: the washer is on the leg face with the margin on each side; the minimum raise formula; a too-large washer fails; a washer near the shelf fails; no material below the legs (no -Z).
- `suites/anchor_extension.py` `AnchorExtensionSuite`: the front-anchor Y and Z bounding box is equal to the owner anchor plus the raise; the extension is only along +X; the extension length is the computed minimum (1 mm shorter fails); the rear anchor is equal to the owner anchor plus the raise only (a changed rear anchor fails); the deck end gap >= 2.0.
- `suites/sensor_seat.py` `SensorSeatSuite`: the tab fits the canal (width and depth clearance, fillet present); the rear stop and the front lip touch nothing; the lip is below the aperture; a tall lip fails; a tab off-center fails.
- `suites/latch.py` `LatchSuite`: inner span clearance; header clearance in [2, 4] mm (1.5 fails, 4.5 fails); top tab in the canal; flange preload gap; bolt length is a store length; bolt head on the flange and nut on the shelf underside with the 2 mm margin and wrench room; latch inside the shelf outline.
- `suites/beam.py` `BeamSuite`: the beam cone (aperture 14.9, half-angle 2.385 deg, 1 m) hits no part; a lip in the beam fails.
- Bindings: `tests/test_frame_rev3_washer.py`, `tests/test_rangefinder_*.py`. Existing tests stay. The changed raise (1.5 to 1.0) changes `test_extension_is_the_minimum_for_the_washer_margin`: a spec change, reported to the owner.

## Gates (rev3 gate framework, `mechanical/src/rccar_mech/gates.py`)
- Reuse: `washer_fits`, `_plane_face`, `_face_holds`, `_disc` (washers), `remove_extension` (extend it with a +X shelf band check: material past the chassis face only in the shelf Z band and above the shelf top), `removal_path` (MECH-PATH covers the deck lift past the rangefinder and latch, if they are FIXED parts), `fov` pattern (cone), `StudLock.length` logic (bolt length), `range_cases` (assumed fit values with ranges).
- New module `mechanical/src/rccar_mech/rangefinder_gates.py` (frame_gates.py is about 1000 lines): `MECH-SEAT` (tabs, stop, lip), `MECH-LATCH` (span, header clearance, preload gap, bolts), `MECH-BEAM` (cone). Add them to the `[profile]` of `config/frame_rev3.toml`.
- Components: kind `rangefinder` (contract) with `rangefinder` from `[rangefinder_body]` + `[rangefinder_fit]`. Kind `bolt` with `m3_through` from `[latch_bolt]`.
- Parts: `parts/anchor.py` (`anchor(..., extension=...)` for the front end only), new `parts/latch.py`, new `parts/rangefinder.py` (reference body with header and canals). `models/frame_rev3.py` adds `anchor_front` with the extension, `latch`, `ref_rangefinder`, the latch bolt references.

## Dimensioned iso image (owner verification)
`render.py` `iso_png(..., dims=[(p0, p1, text), ...])`: draws each dimension line and its label in the projected view. A test checks the projected end points and the label count. Images:
1. Front anchor with the chassis washers: washer OD 8, margin to the shelf underside >= 2.0, shelf raise 1.0, leg bottom unchanged (no -Z).
2. Front anchor with the extension: extension length, deck end gap, tab, stop, lip, latch-to-header clearance.
Both go to the PR status comment (`make pr-status`) for the owner check.

## Steps
1. `mech-frame-rev3-build`: tests for `WasherClearanceSuite` (red), then the DIN 433 facts and the code, `make mech-test`, `make mech-check MODEL=frame_rev3` (and the coupon models), dims image 1, `make views`, feature-evaluator, commit, push, `make pr-status PR=36`.
2. New branch, plan folder (approved with this plan), commit it.
3. Feature `rf-facts`: facts + components + their tests.
4. Feature `front-shelf`: AnchorExtensionSuite, then the extension and the band check.
5. Feature `rf-seat`: SensorSeatSuite + BeamSuite, then tab, stop, lip, MECH-SEAT, MECH-BEAM.
6. Feature `rf-latch`: LatchSuite, then latch part, bolts, MECH-LATCH.
7. Integration: dims image 2, `make views`, skill `simplify` (> 100 source lines), `code-review`, `mech-reviewer`, feature-evaluator for each feature, CI, `make pr-status`.
- Never run `make mech-test` and `make mech-check` at the same time (VM 8 GB, about 5.6 GB in use now).

## Verification
- `make mech-test` (all suites), `make mech-check MODEL=frame_rev3` exit 0 with MECH-SEAT, MECH-LATCH, MECH-BEAM pass; `lock_coupon`, `lock_joint` still pass.
- `make checks` (views stamp current), `make context`, CI on both PRs.
- The dimensioned images are in the PR comments. The owner checks the values and the STEP in SolidWorks.
- Not verified by the checks: print fit of the tabs in the real canal (assumed canal size), clamp force, the real header position (scaled from the datasheet figure), vibration.

## Skill references
Add lessons and check-matrix rows to the `mech-design` skill references as needed, and list them in the report. Owner 2026-12-03: do not run `plugin-dev:skill-reviewer` for this task.
