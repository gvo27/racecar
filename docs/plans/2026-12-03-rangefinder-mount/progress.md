# Progress: rangefinder-mount

## Current state
- Verified now: all 5 features `passing` (evaluator Accept). CI passes on PR #39 at d059d08. Status comment: https://github.com/gvo27/racecar/pull/39#issuecomment-7405038949
- Active feature: none. The owner answers the open questions of the README and reviews the views.
- Blocker: none
- Next step: wait for the owner (README "Open questions (owner)"). After #36 merges, retarget #39 to `mech-frame-rev3`.

## Session log

### 2026-12-03 (rf-integration)
- Goal: labeled view, views, reviews, PR status.
- Done: rangefinder view; simplify; code-review and mech-reviewer findings fixed (flange strain: preload 0.1 mm); print orientations and owner questions in the README.
- Verification run: build/verify-rf-integration.log (23 gates, 269 tests, 325 checks).
- Commits: ac57938, 5799b4f.
- Risk: see README "Open questions (owner)".
- Next step: feature-evaluator round 2, then `make pr-status PR=39`. Round 1 fixes: reviews.md, tab label, this line.

### 2026-12-03 (rf-latch)
- Goal: feature `rf-latch`.
- Done: LatchSuite first (5c08755, red), then the latch, its bolts and MECH-LATCH (843d1a8). Fixes found by the gates: the top canal cutter, the head margin at the end of the header range, the anchor hole count. Skill references: lessons 11 to 13, check-matrix rows (no skill-reviewer run: owner 2026-12-03).
- Verification run: `build/verify-rf-latch-final.log` (23 gates, 255 tests, 325 checks).
- Commits: 5c08755, 843d1a8.
- Risk: the clamp force and the creep of the print are not checked; the header and canal values are scaled from the figure.
- Next step: feature-evaluator for `rf-latch`.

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
