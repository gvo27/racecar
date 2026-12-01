# Progress: mechanical-frame-rev3

## Current state
- Verified now: the plan folder and `make smoke` exist. The session scripts are equal to the `setup-shop` templates. No rev3 model, config or test exists.
- Active feature: none. The feature list is empty until the owner approves it.
- Blocker: the owner must approve the repo update (2026-12-01 entry) before the rev3 plan starts.
- Next step: after the owner approves the repo update, write the rev3 plan from the owner message of 2026-12-01, and propose the feature list.

## Session log

### 2026-12-01
- Goal: skill `setup-shop` and migration tasks 1 to 3 of the PR #34 comment, before the rev3 plan. The owner dropped tasks 4 to 6.
- Done: updated `scripts/open.py` and `scripts/close.py` from the templates. `close.py` replaces `plugins_reset.py` (archived with its test). Added `CONTEXT_ARGS`. `CONTEXT_CHECK` reads `CLAUDE_CONFIG_DIR`. Added tests for the new steps. The owner sent the anchor design (STL) and the rev3 requirements in the session. They are not in the repo yet, and no work on them started.
- Verification run: the 12 new tests failed with the old scripts and pass with the new scripts. `make checks`: 312 passed. `make context`: no findings. The runs of `make open` and `make close` are in PR #34.
- Commits: branch `mech-frame-rev3`.
- Risk: no independent review ran. The owner inputs are only in the session until the plan starts.
- Next step: see "Current state".

### 2026-11-30
- Goal: start the multi-session workflow (user skill `engineering-workflow`) for rev3. Scaffolding only, no plan of the work.
- Done: moved the staged plan file to this folder as `README.md`. Added `features.json` (empty) and this file. Added the target `make smoke`. The migration tasks for the repo are in a comment on the rev3 draft PR.
- Verification run: `make smoke`, `make checks` and `make context` (results in the draft PR).
- Commits: branch `mech-frame-rev3`.
- Risk: the steps and the verification improvements in `README.md` are staged notes. The owner did not approve them as features.
- Next step: see "Current state".
