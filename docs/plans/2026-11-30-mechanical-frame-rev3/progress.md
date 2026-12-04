# Progress: mechanical-frame-rev3

## Current state
- Verified now: all agent features except `payload-lidar` (owner look) are `passing` or under evaluation. Model `frame_rev3` passes 20 gates, also in release mode (no not_checked; MECH-RANGE over 36 range cases). Models `lock_coupon` and `lock_joint` pass.
- Active feature: none. `anchor-washer-din433` is `passing` (evaluator Accept 2026-12-03). `payload-lidar` waits for the owner SolidWorks look; `owner-fit` is owner work.
- Blocker: `payload-lidar` waits for the owner to look at `build/mech/frame_rev3/frame_rev3.step` in SolidWorks.
- Resolved 2026-12-02: the MECH-WALL finding (deck corner near a Pi pilot hole) is fixed with the Pi 2 mm further back (pi_x 34). `vehicle-fit` waits for the evaluator re-grade.
- Next step: owner items: README "Open after review" 3 to 6, the SolidWorks look, the measurements in `docs/mechanical/handoff.md`. Ask the owner for the SolidWorks look of `frame_rev3`. Branch `mech-frame-rev3-build` (PR into `mech-frame-rev3`). After the owner merges that PR, plan the rangefinder mount (issue #35).

## Session log

### 2026-12-03 (DIN 433 chassis washer)
- Goal: owner 2026-12-03: a small washer on each anchor-to-chassis bolt, clearance tests, no -Z growth, a labeled iso image for the owner check.
- Owner approval of the feature change: the plan `docs/plans/2026-12-03-washer-rangefinder.md` (approved 2026-12-03, new feature `anchor-washer-din433`).
- Done: `[anchor_bolts]` washer DIN 433 M4; shelf raise 1.0 mm (was 1.5) on both anchors; reusable suite `tests/suites/washer_clearance.py`; `render.Dim` labeled dimensions; `frame_rev3_anchor_washer_iso.png` in `mechanical/views/`.
- Also in this change: `make pcb-views` renders only when `pcb/views` is stale. The KiCad render is not byte-stable, so each `make views` for this feature rewrote the PCB view without a board change. `.claude/rules/mechanical.md` names the views as a second exception to "do not commit generated files": the rule contradicted the views that this feature commits.
- Verification run: `make mech-test` (206 passed), `make mech-check` frame_rev3, lock_coupon, lock_joint (exit 0), `make checks` (324 passed).
- Commits: branch `mech-frame-rev3-build`.
- Risk: the VM has 8 GB (about 5.6 GB in use): run mech-test and mech-check one after the other.
- Next step: feature-evaluator for `anchor-washer-din433`, then the rangefinder mount (plan `docs/plans/2026-12-03-rangefinder-mount/`, branch `mech-rangefinder-mount`).

### 2026-12-02 (re-evaluation fixes)
- Goal: the evaluator findings on the washer change (Block for anchor-pair, Revise for deck-lock).
- Owner approval of the feature change: the owner decision of 2026-12-02 ("add washers ... extend the anchors by the minimum with a 2 mm margin ... keep an unmodified anchor") changes the anchor-pair behavior and step 2; the new text follows it.
- Done: MECH-ANCHOR checks each band against the two leg boxes and flags material below the extended legs; MECH-LOCK uses the worst top washer play; DIN 433 stud washer; the store washers are in the [deck_lock] source for the owner to confirm.
- Verification run: `make mech-test` (191 passed), `make mech-check` for 4 models (exit 0), `make checks` (313 passed), `make context` (no findings).
- Commits: branch `mech-frame-rev3-build`.
- Risk: the memory of the VM (5 GB) is not enough for mech-test and mech-check at the same time: run them one after the other.
- Next step: see "Current state".

### 2026-12-02 (washers, owner decision)
- Goal: owner answers to review items 1 and 2: washers everywhere, radial clearance checks, minimum anchor extension with a 2 mm margin, keep the unmodified anchor, a STEP copy of the anchor.
- Done: washers in the lock (head ISO 7089, top ISO 7093 M5) and on the anchor-to-chassis bolts ([anchor_bolts]); component `tt02_extended_anchors` (shelf +1.5 mm, legs unchanged); MECH-LOCK washer fit checks; MECH-ANCHOR cuts out the extension band and checks that it is leg section only; `mechanical/reference/tt02_anchor_owner.step` and README.
- Verification run: `make mech-test` (188 passed), `make mech-check` for 4 models (exit 0, frame_rev3 top 142.9 mm with the lidar), `make checks` (313 passed), `make context` (no findings).
- Commits: branch `mech-frame-rev3-build`.
- Risk: the M5 fender washer on the M4 bolt is an assumed store part. `anchor-pair` and `deck-lock` changed after their Accept: re-evaluate.
- Next step: see "Current state".

### 2026-12-02 (reviews)
- Goal: skill `simplify`, code review, `mech-reviewer`, PR.
- Done: simplify (shared overlap, corner and copy helpers, session test fixture). Code review: 6 findings fixed (mesh distance memory, MECH-CABLE and MECH-RANGE reporting, partial payload profile, release files). mech-reviewer: fixed the insert depth (5.7 mm insert + 1), a standoff height check, coupon configs that start from `frame_rev3.toml`, the owner measurement list, the nyloc claim. The clamp stack questions go to the owner.
- Verification run: `make mech-test` (181 passed), `make mech-check` for 4 models (exit 0), `make checks` (312 passed), `make context` (no findings).
- Commits: branch `mech-frame-rev3-build`.
- Risk: see README "Open after review".
- Next step: see "Current state".

### 2026-12-01 (vehicle-fit)
- Goal: feature `vehicle-fit`.
- Done: gates MECH-FOOT and MECH-RANGE, `<key>_range` for 17 assumed fit values in `hardware.toml`, `range_checks` in `frame_rev3.toml`, `build_from` in the model. MECH-RANGE found 5 worst-case conflicts; the layout changed to clear them. MECH-CABLE flags holes that run into each other.
- Verification run: `make mech-test` (178 passed, about 7 min), `make mech-check MODEL=frame_rev3` (exit 0, 20 gates), release-mode check (exit 0, not_checked empty), `make checks` (312 passed), `make context` (no findings).
- Commits: branch `mech-frame-rev3-build`.
- Risk: the ranges are estimates. One value changes at a time. `make mech-check MODEL=frame_rev3` takes about 6 min. The deck clears the tyre envelopes by a few mm only.
- Evaluator: Revise 1 (no range for the axle position, steer margin basis, step 1 evidence). Fixed: axle_offset_x range, steer margin 8-14 mm, deck middle x -91..79, Pi -2 mm, owner fit statements in hardware.toml.
- Next step: see "Current state".

### 2026-12-01 (hole-labels)
- Goal: feature `hole-labels`.
- Done: `parts/label.py` (engraved text, pinned font), 4 labels in `frame_rev3.toml`, gate MECH-TEXT, `min_text_stroke` in `print.toml` (assumed), near top PNG in the build.
- Verification run: `make mech-test` (166 passed, about 6 min), `make mech-check` for the 3 models (exit 0), `make checks` (312 passed), `make context` (no findings).
- Evaluator: Revise 1 (label next to its group, engraving depth, rear slots). Fixed: proximity and depth checks, labels moved, lidar 5 mm to the right.
- Commits: branch `mech-frame-rev3-build`.
- Risk: small text on the printer is not proven (coupon). `make mech-test` now takes about 6 min. The Pi and lidar labels have about 0.25 mm top-view space to the lidar body and the Pi.
- Next step: see "Current state".

### 2026-12-01 (cable-holes)
- Goal: feature `cable-holes`.
- Done: `parts/cable.py` (slots sized from the connector components), 4 holes in `frame_rev3.toml`, gate MECH-CABLE.
- Verification run: `make mech-test` (151 passed), `make mech-check MODEL=frame_rev3` (exit 0, 17 gates), `make checks` (312 passed), `make context` (no findings).
- Commits: branch `mech-frame-rev3-build`.
- Risk: the JST pin count and the USB-A and RJ45 plug sizes are `assumed`. The cable bend radius and an angled plug are not checked. The USB-A/RJ45 hole is 24 mm off the center line (owner to confirm at the SolidWorks look).
- Also in this commit: the MECH-FOV rows of `docs/mechanical/conventions.md` and `check-matrix.md` document the port-direction check of 044515f (payload-lidar).
- Evaluator: Revise (progress state, doc attribution). Fixed; the cable column check now includes the wing nuts (test_hole_under_a_wing_nut_fails).
- Next step: see "Current state".

### 2026-12-01 (payload-lidar)
- Goal: feature `payload-lidar`.
- Done: `parts/payload.py` (standoffs, board, lidar and screw envelopes), payload in model `frame_rev3`, gates MECH-MOUNT and MECH-FOV. Layout: board across the rear, Pi beside the lidar, lidar front center with the ports to the rear (yaw -90).
- Verification run: `make mech-test` (134 passed), `make mech-check MODEL=frame_rev3` (exit 0, 16 gates), `make checks` (312 passed), `make context` (no findings).
- Commits: branch `mech-frame-rev3-build`.
- Risk: the board, Pi and lidar heights and the footprint are `assumed`. The Pi edge is 3 mm inside the assumed footprint. Cables are not modeled. The owner did not look at the model in SolidWorks yet.
- Evaluator: Block (owner step). Fixed the agent findings: MECH-FOV checks the port direction, step 4 evidence, Pi facts test.
- Next step: see "Current state".

### 2026-12-01 (deck-lock)
- Goal: feature `deck-lock`.
- Done: `parts/deck.py` (outline, round front holes, rear slots, nut pockets), wing nut envelopes, gates MECH-MATE, MECH-CONT, MECH-PATH and MECH-LOCK on the deck, model `lock_coupon`, M5 lock for the swap test.
- Verification run: `make mech-test` (123 passed), `make mech-check` for `frame_rev3`, `lock_coupon` and `lock_joint` (exit 0), `make checks` (312 passed), `make context` (no findings).
- Evaluator: Revise 1 (M5 swap needed a design change, loose test reasons, wall and washer checks on design values only). Fixed in c2317d2 and 6d054ec: model `lock_joint`, reasons asserted, MECH-LOCK measures the deck. Revise 2: this log entry.
- Commits: branch `mech-frame-rev3-build`.
- Risk: the deck is 6.5 mm thick and spans 208 mm between the shelves. No check proves its stiffness. The finger room (10 mm all round) is `assumed`.
- Next step: see "Current state".

### 2026-12-01 (anchor-pair)
- Goal: feature `anchor-pair`.
- Done: model `frame_rev3` (two anchors, four stud envelopes, two chassis zones), `parts/anchor.py`, `meshdist.py`, gates MECH-ANCHOR and MECH-LOCK (below the shelf) in `frame_gates.py`.
- Verification run: `make mech-test` (95 passed), `make mech-check MODEL=frame_rev3` (exit 0, 11 gates pass), `make checks` (312 passed), `make context` (no findings).
- Commits: branch `mech-frame-rev3-build`.
- Risk: the shelf height, the wrench width and the chassis zone depth are `assumed`. The anchor change (two stud holes) needs a coupon and a fit test (owner-fit).
- Next step: see "Current state".

### 2026-12-01 (components)
- Goal: feature `components`.
- Done: `mechanical/src/rccar_mech/components.py` with 6 kinds and 8 components. The rev3 facts in `hardware.toml`. Found that the STL tolerance of build123d is relative, and fixed `export.write_stl` (lesson 10).
- Verification run: `make mech-test` (81 passed), `make mech-check MODEL=test_bracket` (exit 0), `make checks` (312 passed), `make context` (no findings).
- Commits: branch `mech-frame-rev3-build`.
- Risk: the plug sizes, the wing nut, the wrench, the store lengths, the ear plate and the shelf height are `assumed`.
- Next step: see "Current state".

### 2026-12-01 (gate-framework)
- Goal: feature `gate-framework`.
- Done: gate registry, component contracts, `[profile]` table in the design file, 5 result states, `check --release`. `make mech-release` refuses a `not_checked` gate. The base checks run as 9 base gates.
- Verification run: `make mech-test` (69 passed), `make mech-check MODEL=test_bracket` (exit 0, same findings, mass and hashes as before), `make checks` (312 passed), `make context` (no findings). Evaluator: Revise for the handoff (this entry).
- Commits: f8b27ac, 99a26f7 on `mech-frame-rev3-build`.
- Risk: `make mech-release` was not run end to end, because it writes the tracked release folder. A CLI test covers the refusal.
- Next step: see "Current state".

### 2026-12-01 (authorization)
- Goal: record the cable hole request and the authorization.
- Done: the owner asked for 2 or 3 JST holes on the center line, away from the edges, and one central USB-A and Ethernet hole near the Pi and the power board. The owner confirmed that the deck center can be wider inside the footprint. Changed `cable-holes`, `deck-lock` and `vehicle-fit` from the owner message. Set all features to `not_started`.
- Verification run: `make checks` and `make context`.
- Commits: branch `mech-frame-rev3`.
- Risk: the plan-view estimate puts the Pi and the board across the center line, so the free center line is short.
- Next step: see "Current state".

### 2026-12-01 (lug nut method)
- Goal: the owner asked for a longer deck inside the top-view footprint. The owner also asked for the lug nut method with store parts, and an issue for the rangefinder mount.
- Done: changed the lock to four fixed M4 studs (bolt, washer and hex nut on the shelf). The deck has clearance holes, pockets for the stud nuts, and slots at the rear. The deck goes onto all studs at the same time. The deck length can go to 268 mm (printed on the bed diagonal). Opened issue #35 for the LIDAR-Lite v4 mount. Changed `deck-lock`, `components`, `anchor-pair` and `owner-fit` from the owner message.
- Verification run: `make checks` and `make context` (results in PR #34).
- Commits: branch `mech-frame-rev3`.
- Risk: a longer deck does not add room between the nut pairs. The stud nut can loosen if a wing nut turns the stud. Not tested.
- Next step: see "Current state".

### 2026-12-01 (owner answers)
- Goal: update the plan with the owner answers. The owner said: do not implement before authorization.
- Done: recorded the approval of the feature list. Changed the features with the owner answers (approved by the same owner message): battery out of scope, so `vehicle-fit` checks deck removal and not a battery path. The lock has no anti-turn feature, because a wrench holds the head in the free zone below the shelf. The deck stays 80 mm wide or less. The cable holes serve the servo, the motor and a future encoder. The lidar ports point to the center, so the ears lie along X. The wing nut is a store part.
- Verification run: `make checks` and `make context` (results in PR #34).
- Commits: branch `mech-frame-rev3`.
- Risk: the lidar with the ears along X needs about 20 mm more length (estimate). The plug sizes, the wing nut and the wrench are not measured.
- Next step: see "Current state".

### 2026-12-01 (plan)
- Goal: write the rev3 plan from the owner message. The owner approved the repo update and the start of the plan.
- Done: saved the anchor STL (same bytes as the upload) and the datasheet PDF. Measured the anchor. Read the lidar drawing (pages 8, 9, 13). The owner chose the official lidar values: 3.20 mm holes, not 4 mm. Reviewed upstream check frameworks. Did a plan-view estimate of the layout. Wrote the proposed feature list, which replaces the staged steps. The staged notes are in git history.
- Verification run: mesh measurement in the CAD image (watertight, circle fit residual 0.0 mm). `make checks` and `make context` (results in PR #34). No model exists, so `make mech-check` was not run for rev3.
- Commits: branch `mech-frame-rev3`.
- Risk: no measured height, vehicle width or plug size. The layout is an estimate, with little room near the wing nuts. No independent review ran.
- Next step: see "Current state".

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
