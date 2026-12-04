# Progress: rangefinder-mount

## Current state
- Verified now: `rf-facts` facts and components (tests/test_rangefinder_facts.py, 6 passed). Base: `mech-frame-rev3-build` at 63ba13f (washer DIN 433, views with part STEP files).
- Active feature: `front-shelf`. `rf-facts` is `passing` (evaluator Accept).
- Blocker: none
- Next step: finish `front-shelf` (shelf extension, MECH-ANCHOR seat band, AnchorExtensionSuite).

## Session log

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
