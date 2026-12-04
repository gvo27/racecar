# Progress: rangefinder-mount

## Current state
- Verified now: `rf-facts` facts and components (tests/test_rangefinder_facts.py, 6 passed). Base: `mech-frame-rev3-build` at 63ba13f (washer DIN 433, views with part STEP files).
- Active feature: `rf-latch`. `rf-facts`, `front-shelf`, `rf-seat` are `passing`.
- Blocker: none
- Next step: `rf-latch` (LatchSuite first, then the latch part and MECH-LATCH). Evaluator notes to take: seat_parts must report unknown or duplicate solids; extension 21.73 mm (finger room) for the owner report.

## Session log

### 2026-12-03 (front-shelf, rf-seat)
- Goal: features `front-shelf` and `rf-seat`.
- Done: seat layout (x_back 132.23 from the wing-nut finger room, extension 21.73 mm), shelf extension, tab, stop, lip, `ref_rangefinder`, MECH-SEAT, MECH-BEAM, MECH-ANCHOR seat handling, range cases, suites. Fix of `checks._cyl` (convex fillet taken for a hole).
- Verification run: `build/verify-f09adc5.log`: mech-test 236 passed, mech-check of 3 models exit 0, make checks 325 passed.
- Commits: f09adc5 (both features: they share files).
- Risk: an earlier mech-test run of front-shelf alone ran while files changed; its result is not used.
- Next step: feature-evaluator for both features.

### 2026-12-03 (rf-facts)
- Goal: feature `rf-facts`.
- Done: `[rangefinder_body]` (datasheet page 1, confirmed), `[rangefinder_fit]` (scaled from the figure, assumed with ranges), `[latch_bolt]` (ISO 4017 hex bolt, ISO 4032 nut, no washers); kinds `rangefinder` and `bolt`. Evaluator Revise: the bolt type was ISO 4762 against the approved plan, the views were stale, this log was missing. All fixed.
- Verification run: `tests/test_rangefinder_facts.py` (6 passed), `make views`, `make checks` (325 passed), `make mech-test` (215 passed).
- Commits: 64e0417, and the fix commit after it.
- Risk: the header and canal values come from the figure, not from a measurement.
- Next step: feature-evaluator for `rf-facts`, then `front-shelf`.

### 2026-12-03
- Goal: start issue #35 after the owner approval of the plan `docs/plans/2026-12-03-washer-rangefinder.md`.
- Done: branch `mech-rangefinder-mount`, this plan folder, the header and canal values scaled from the datasheet figure (README).
- Verification run: `make context`.
- Commits: branch `mech-rangefinder-mount`.
- Risk: the header and canal values come from a figure, not from a measurement.
- Next step: feature `rf-facts`.
