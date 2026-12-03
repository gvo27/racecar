# pcb/: agent notes

Facts and conventions: `docs/pcb/conventions.md`. Lab directory: key `dir` of `pcb/config/lab.toml`. Checks: the `## Verify` section of the pcb skills (`pcb/.claude/skills/`).

- The tools run only in the KiCad image (`make kicad-image`). Do not run them with the host python.
- Before each push of a change to `src/rc_power_board.kicad_pcb`: run `make views`, then commit `pcb/views/`. `make checks` fails when the view is stale.
