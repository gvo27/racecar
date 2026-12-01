# Mechanical archive: frame rev1 and frame rev2

Status of both revisions: **unusable** (owner, 2026-11-30). Do not print them. They are history and a source of code for the next revision.

| Revision | Status | Reasons (owner, 2026-11-30) |
| --- | --- | --- |
| `frame_rev1/` | unusable | The mounting position conflicts with chassis parts. Too many flaws. Rev1 also does not model the motor barrel |
| `frame_rev2/` | unusable | The anchor snap pin does not reach through the deck, so the deck is not held. The deck conflicts with chassis parts near the front. The motor plate is a flimsy plastic part, not a stable mount. Details: `frame_rev2/print_findings.md` (P-002 to P-004) |

| Folder | Content | Old path |
| --- | --- | --- |
| `frame_rev1/` | Model, design parameters, tests | `mechanical/src/rccar_mech/models/frame_rev1.py`, `mechanical/config/frame_rev1.toml`, `mechanical/tests/test_frame_rev1.py` |
| `frame_rev2/` | Model, design parameters, tests, snap anchor part, print findings log | `models/frame_rev2.py`, `config/frame_rev2.toml`, `tests/test_frame_rev2.py`, `parts/anchor.py`, `docs/mechanical/releases/rev2/print_findings.md` |
| `frame_shared/` | Code that both revisions use: deck outline and splice, chassis interfaces, board and Pi mounts, shared acceptance | `models/_frame.py`, `parts/chassis_if.py`, `parts/deck.py`, `parts/mounts.py` |

The files keep their old paths in their text. They do not run here. To use one again, move it back to its old path in `mechanical/` and run `make mech-test`. The plan of both revisions: `docs/archive/plans/2026-11-27-mechanical-frame.md`. Renders of the PR heads: branch `mech-previews`.
