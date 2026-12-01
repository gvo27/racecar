# Plan: frame rev3 for the TT-02 (staged)

Status: active (2026-11-30, staged). No design work starts before the owner gives the new anchor design.

## Files
- `features.json`: the scope and the status of each feature (the owner of the status). It is empty until the owner approves the feature list.
- `progress.md`: the current state and the session log. Read it first.

The steps and the verification improvements in this file are staged notes. They are input for the feature list, not approved features.

## Context
Frame rev1 and frame rev2 are unusable on the car (owner, 2026-11-30). Status, reasons and the archived code: `docs/archive/mechanical/README.md`. The findings of rev2: `docs/archive/mechanical/frame_rev2/print_findings.md` (P-002 to P-004). The plan of rev1 and rev2: `docs/archive/plans/2026-11-27-mechanical-frame.md`.

Rev3 has two new inputs:
- A new anchor design from the owner (not received yet).
- A new lock: a bolt that faces upward through the deck, and a wing nut on it (owner, 2026-11-30). The wing nut turns by hand, so the invariant "the frame releases without tools" stays true.

## Base draft: frame rev2
Use the archived frame rev2 as the base (owner, 2026-11-30): the rev3 board and Pi mount positions line up well.
- Keep from rev2: the board and Pi placement and the standoffs (`pcb_*`, `pi_*` keys in `docs/archive/mechanical/frame_rev2/frame_rev2.toml`), the board and Pi mount code (`frame_shared/_frame.py`, `frame_shared/mounts.py`), the one-piece deck outline (`frame_shared/deck.py`, to change at the front), and the sensor rail blocks.
- Do not keep: the snap anchor (`frame_rev2/anchor.py`) and the motor plate as a structural mount (P-004). The front of the deck must change: it hits chassis parts (P-003).
- Copy the files from the archive to `mechanical/` under rev3 names. The archive stays as it is.

## Open inputs (owner)
1. The new anchor design: where it mounts on the chassis, how it mounts, and its parts.
2. The chassis parts near the front that the deck hit (P-003): what they are, and their size and position (measure, or a photo with a scale).
3. The wing nut lock: bolt size (M3, M4 or M5), bolt length, wing nut model and height. How the bolt is held in the anchor (nut trap, heat-set insert, or a head pocket). Is a lock against vibration necessary (nylon insert or a spring washer)?
4. The measured heights: the anchor top and the deck support points above the ground. Rev2 failed on assumed heights (P-002).

## Steps (after the inputs arrive)
1. Record each input in `hardware.toml` with `status` and `source`. Add the wing nut and the bolt to `[fasteners]`.
2. Write the failing tests first, including the new lock and envelope checks of the next section.
3. Copy the base code from the archive as `frame_rev3` (model, config, tests). Remove the snap anchor and the front-post interface. Add the new anchor interface and the wing nut lock.
4. Make the test prints of the next section before the full print.
5. Skill `mech-design` workflow: checks, `simplify`, agent `mech-reviewer`, `code-review`, owner SolidWorks review.

## Verification improvements (to do before the rev3 design)
The checks of rev1 and rev2 passed, but the parts failed on the car (lesson 9 in `mechanical/.claude/skills/mech-design/references/lessons.md`). Add these before the rev3 model is accepted:

1. **Lock engagement check (new check id, for example MECH-LOCK).** The bolt tip stands above the deck top by the wing nut height plus a minimum thread engagement. The check uses the bolt, the wing nut and the deck as solids, not only numbers.
2. **Range check of assumed values.** Each `assumed` dimension that sets a fit (heights, hole positions) gets a range. The lock check and the clearance checks must pass at the worst case of the range, not only at the nominal value (worst-case stack-up, not RSS).
3. **Chassis envelopes.** Model each chassis part near the frame as a `ref_` envelope (front parts of P-003, steering, motor, motor plate). A conflict with a part that has no envelope cannot be found.
4. **Mount stiffness gate.** A chassis part is a structural mount only if the owner confirms it. Mark it in `hardware.toml` (for example `structural = true`, with a source).
5. **Assembly path.** Check the install and removal paths: the deck goes down over the bolt, the wing nut turns with room for the fingers, the battery lifts out.
6. **Test prints before the full print.** Print a coupon of each lock and each mount point (bolt, wing nut, deck strip, anchor) and fit it on the car. Log each result in a print findings log (P-NNN), like `docs/archive/mechanical/frame_rev2/print_findings.md`. A full print needs a passed coupon.
7. **Fit gauge for the workshop printer.** Print a hole and slot gauge on the Bambu Lab X1 Carbon (`docs/workshop/inventory.toml`) to replace the assumed `hole_comp` and `min_wall` in `print.toml`.

## References for the verification techniques
In this repo (proven on the mill board):
- The mill tuning loop: `docs/techctcarvera/README.md` ("Tune a prototype"): make a prototype, examine it, change one tuning value with `status` and `source`, build again. It has a symptom table that maps each defect to the key to change. Use the same loop for the print values.
- The rule "DRC-clean does not mean millable" (skill `pcb-mill`): a separate check against the real machine limits. Here: "check-clean does not mean it fits the car".
- The milling findings log of rev3 (F-NNN entries, branch `rev3-milling-findings`, #22): one entry per finding, with status `verified` or `reported`.

Outside this repo (candidates, not vetted yet; vet each with skill `upstream-research` against the pinned build123d 0.13.0):
- build123d joints (https://build123d.readthedocs.io/en/stable/joints.html): place the deck, the anchor, the bolt and the wing nut with `RigidJoint` and `connect_to`, so the assembly comes from the mount points and not from copied coordinates.
- gusset (https://github.com/frk2/gusset): assembly checks on build123d joints: degrees of freedom, floating parts, and interference over the range of motion of each joint. Candidate for the assembly path check (item 5).
- CadQuery assembly tests (https://github.com/CadQuery/cadquery/blob/master/tests/test_assembly.py): parametrized constraint tests and position checks with `pytest.approx`.
- CI for CAD (https://cadclaw.io/ci-for-cad/): check families for STEP assemblies, including worst-case tolerance stack-up (item 2).
- bd_warehouse fasteners (https://bd-warehouse.readthedocs.io/): `ClearanceHole`, nuts and `HeatSetNut` from fastener data. A candidate for the bolt and nut geometry of the lock (item 1). Hole compensation is not included, so add `hole_comp`.
- An independent oracle (https://github.com/500ft/autonomous-racing-systems/pull/26): a second model must agree with the first (mass properties) before a part is accepted.

## Verification of this plan
- `make smoke`, `make checks` and `make context` pass.
- The verification of each feature goes into `features.json` when the owner approves the list.
