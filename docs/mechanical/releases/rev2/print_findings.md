# Frame rev2: workshop print findings

This log records the findings of the frame rev2 prints at the workshop, one entry for each finding. The model is `frame_rev2` (`mechanical/src/rccar_mech/models/frame_rev2.py`, parameters in `mechanical/config/frame_rev2.toml`). A finding that changes a print value also changes `mechanical/config/print.toml`. That file holds the current value. This log holds the history.

Status of an entry: `verified` (measured or seen on a printed part or on the printer), `reported` (a statement that nobody checked yet), `open` (a question without an answer).

Owner steps before the first print: `docs/mechanical/handoff.md` (the anchor print gate, the snap test print).

## P-001: the workshop printer is a Bambu Lab X1 Carbon (2026-11-28, reported)

- Found: owner statement, 2026-11-28.
- Spec sheet (https://public-cdn.bambulab.com/store/bambulab-X1-carbon-tech-specs.pdf): build volume 256 x 256 x 256 mm, standard nozzle 0.4 mm hardened steel (0.2, 0.6 and 0.8 mm are options). The full build height is only available without the AMS (https://wiki.bambulab.com/en/knowledge-sharing/print-volume-limitations).
- Changed in `print.toml`:
  - `[process]`: `printer` added. Status stays `assumed`: the nozzle on the printer and the layer height are not confirmed.
  - `[bed]`: 250 x 250 mm stays (owner value, 2026-11-27). It is 6 mm less than the spec sheet, so it keeps a margin.
  - `[bed_height]`: 250 mm, now `confirmed` from the spec sheet (256 mm), with the same margin.
- Effect on frame rev2: none. The deck is 232 x 132 mm and fits the bed with the old values. `MECH-BED` does not change.
- Open (owner): the filament (`[material]`), the nozzle on the printer, and the slicer profile (layer height, walls, infill).
