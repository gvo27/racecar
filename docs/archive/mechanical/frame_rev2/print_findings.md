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
- Moved (2026-11-30): the printer record is now `docs/workshop/inventory.toml`. `[process]` of `print.toml` points to it.

## P-002: the snap pin does not reach through the deck (2026-11-30, verified)

- Found: owner, on the car. The locking tab (snap pin) of the anchor does not reach through the deck slot. The deck is not held at the rear.
- Design: the latch has almost no tolerance in Z (`docs/mechanical/handoff.md`, anchor print gate). The pin height comes from `top_z` of `[motor_plate_position]` (40 mm, assumed) and the deck height from `base_z` of `[body_posts]` (assumed). Neither value was measured.
- Verification gap: all checks passed on the assumed values. No check tested the latch over the range of the assumed values, and no test print of the latch on the car came before the full print.

## P-003: the deck conflicts with chassis parts at the front (2026-11-30, verified)

- Found: owner, on the car. The deck hits chassis parts near the front. Frame rev1 has the same problem.
- Verification gap: the chassis references (`refs.chassis`) model only the body posts, the battery, its holder and the wheels. The checks cannot find a conflict with a chassis part that has no envelope.

## P-004: the motor plate is not a stable mount (2026-11-30, verified)

- Found: owner, on the car. The motor plate is a flimsy plastic part screwed to the chassis. It cannot hold the rear of the deck in a stable position.
- Verification gap: the design took the motor plate as a structural mount from a reference part (`tt02` reference STL) without a check of its stiffness on the car.

## Result

Frame rev2 is unusable (owner, 2026-11-30). It is archived: `docs/archive/mechanical/README.md`.
