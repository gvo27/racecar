# Plan: full-system view with the staged chassis + one folder for each design in mechanical/

Status: done (2026-12-05, waiting for the owner review in the PR)

## Context
The owner asks for two changes (2026-12-05):
1. A full-system view: the frame on a staged chassis (wheels and other chassis envelopes), as the rev2 views had. It is for human viewing only.
2. Tidy `mechanical/`: the rev3-specific files go into one folder in `mechanical/src/`. The modular logic (shared library, reusable test suites) stays shared. Goal: an easy start of rev4.

Owner answers (2026-12-05): one folder for each design (`mechanical/src/frame_rev3/`). New branch `mech-design-folders` on top of `mech-rangefinder-mount`, new draft PR stacked on #39.

## Split rule
- Shared library (`mechanical/src/rccar_mech/`): code that reads the car facts, the components and a design file. Gates, parametric parts, reference envelopes (`refs.py`), render, export, diff, params, the model registry, the pipeline test part `test_bracket`.
- Design folder (`mechanical/src/frame_rev3/`): the decisions of one design. The model modules (`frame_rev3`, `lock_coupon`, `lock_joint`), their design files (`config/`), their test bindings (`tests/`) and their views (`views/`).
- Shared facts stay in `mechanical/config/` (`hardware.toml`, `print.toml`): the car and the printer do not change with a design revision. `mechanical/reference/` stays (owner anchor of the car).
- Reusable test suites stay in `mechanical/tests/suites/`. Library tests stay in `mechanical/tests/`.

## Steps
1. System view (test first): a model can give `system_view(asm, cfg)`. `mech-build` writes `<model>_system.step` and `<model>_system_iso.png`. The frame_rev3 system view adds the rev2 chassis envelopes of `refs.py` (wheels, body posts, battery and holder, motor barrel) to the assembly. The gate assembly does not change.
2. Registry: the model registry finds the models of each design package in `mechanical/src/` (a package with `MODELS`). `models.config(name)` reads `<design>/config/<name>.toml`.
3. Move (git mv) the rev3 model modules, design files, test bindings and views. Shared fixtures go to `mechanical/conftest.py`. pytest reads `tests/` and `src/`.
4. Update the references: Makefile (views per design folder), CI workflow, `scripts/cad_views.py` inputs, READMEs, docs, rules, skill, agent.
5. A test keeps the split: the library does not import a design package, and no design file is in `mechanical/config/`.
6. `make views`, `make checks`, `make mech-test`, `make mech-check MODEL=frame_rev3`. simplify, code-review, mech-reviewer. PR with a status comment.

## Not in scope
- No geometry change of a printed part. The STEP files of the printed parts must stay the same (`make mech-diff`).
