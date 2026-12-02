# Check matrix

The automatic checks run as gates in `make mech-check MODEL=<model>` (`gates.py`, `frame_gates.py`, `checks.py` and the model `acceptance()`). The profile of the design file selects them. The ids are in `docs/mechanical/conventions.md`.

| Id | Pass condition | It cannot find |
| --- | --- | --- |
| MECH-VALID | Each part is a valid solid with a volume | A valid solid with the wrong shape |
| MECH-LABEL | Each leaf part has a label. No two parts have the same label | A wrong label |
| MECH-HOLE | The holes of the acceptance list are there, with the expected diameter and position. No extra hole | Holes that are not full cylinders (slots, half holes). Holes on a tilted axis need their own criterion. The acceptance list comes from the same layout code as the geometry: a wrong layout passes. A model test must calculate the critical holes again from the source (example: `docs/archive/mechanical/frame_rev2/test_frame_rev2.py`). Two hole types with the same printed diameter look the same to a diameter filter: filter by part too |
| MECH-WALL | The wall from a hole to the faces that do not touch it is at least `min_wall` | Thin walls without a hole: ribs, tabs, a thin floor |
| MECH-INTERFERE | No two parts overlap by more than the contact tolerance (printed and `ref_`) | A part that is too close but does not touch: use MECH-CLEAR |
| MECH-CLEAR | Each named pair of the acceptance list keeps its minimum gap | A pair that nobody listed |
| MECH-HEIGHT | The printed parts stay below `printed_top_max` of the design file | The height of the boards and sensors on top (read `top z` and the ref envelopes) |
| MECH-SNAP | The prong strain of a snap hook (cantilever estimate 3 y c / L², c from the section centroid) is at most `snap_strain_max` | Fatigue, creep, layer bonds, the real release force: make a test print |
| MECH-BED | Each printed part fits the print bed (turned about Z) | Print orientation, overhangs, supports |
| MECH-MESH | The STL is watertight and its winding is consistent | Tessellation that is too coarse for a small hole |
| MECH-STEP | The STEP file read back has the model volume, bounding box and labels | Colors in SolidWorks (owner check) |
| MECH-EXPORT | The STEP and STL files exist. A warning if the model has no printed part | - |
| MECH-ACCEPT | The `acceptance()` findings of the model | What the acceptance list does not name |
| MECH-ANCHOR | Each anchor, moved back to the STL frame with its stud holes filled and an extension band cut out (the band must be leg section only), equals the owner STL: box, volume and surface distance both ways, in a tolerance from the STL mesh. The chassis holes, the span, the center and the width match the facts | A wrong fact in `[anchor_owner]` that the STL also has. The fit on the car |
| MECH-LOCK | Washers: the stud head washer on the shelf underside and each anchor-to-chassis bolt washer on its leg face lie fully on the face with the [anchor_bolts] margin; the top (fender) washer has the margin to the deck edge and its bearing ring is on solid deck through the full thickness. Below the shelf: each stud head is outside the chassis zone (`free_from_edge`), and an open-end wrench has room from the side of the car. On the deck: a store bolt length takes the full wing nut thread, the deck clears the stud (`lock_min_gap`), the wall above the pocket (measured on the deck) is at least `min_wall`, a washer ring of `washer_bearing_min` lies fully on the deck top (no hole, slot or edge under it), and no other part is in the wing sweep or the finger room | The real wrench, wing nut and fingers: confirm on the lock coupon. Loosening under vibration |
| MECH-MATE | Each stud axis goes through a shelf hole and a deck hole of the clearance size (rear: a slot of that width over the span tolerance). The deck bottom rests on each shelf | Hole position errors along the slot. The clamp force |
| MECH-CONT | Each printed part is one solid. Each carried part (deck, payload) reaches a chassis zone through touching parts | Strength and stiffness of the path. A contact of zero area counts as a contact |
| MECH-PATH | The deck and the carried parts lift straight up past the fixed parts (anchors, studs, chassis) in steps of `path_step`, also with the rear studs moved by `span_tol` | A path that is not straight up. A feature thinner than `path_step` |
| MECH-MOUNT | The deck has each mount hole: board holes from the KiCad file and the Pi facts, lidar ear holes from the datasheet, each at the placement of the design file, with the insert or pilot diameter. A store lidar screw engages its insert by `screw_engage` and stays in the deck | The thread of an insert in the print. A placement that is wrong in the design file |
| MECH-FOV | The lidar seat is the deck top (lowest seat). No other part reaches `window_z0` above the seat. The lidar is the highest part. The port side (yaw and `ports_side`) faces the car center | Cables (not modeled). Parts outside the model (the car body, a wheel at full travel above the band) |
| MECH-CABLE | The plug section of the connector component, with `cable_clearance` and `hole_comp`, passes the deck at each hole of `cable_holes`. The column of `cable_plug_len` above and below each hole is free of parts. Measured on the deck: each hole void is `cable_edge_min` from the edge and `cable_web_min` from every other void. The plug zone at the lidar port face is free | A bent plug, the wire bend radius, a plug that turns in the hole. The cable list is a design choice: confirm it with the owner |
| MECH-TEXT | Each hole group (`LABEL_GROUPS`) has a label of the form `<thread> <CLR|INS|PIL> Ø<d>`. The thread and kind come from the facts. The diameter is measured on the deck holes (minus `hole_comp` for CLR) and must equal the fact size. The box around the glyphs is on the deck, `min_wall` from every deeper void, not over a hole, and free of parts for `label_view_h`. The engraving removes material. The mean stroke (2 x area / perimeter) is at least `min_text_stroke` | The real print of small text: confirm on the deck strip coupon. The box is larger than the glyphs, so the distance checks are conservative |
| MECH-FOOT | Top view: each printed and carried part is inside the tyre footprint (`track`, `tyre_w`, `wheelbase`, `tyre_d`), clear of the tyre envelopes (front with `steer_margin`), and no wider than `shelf_x` above each anchor | Parts of the car body and the bumpers (not modeled). Suspension travel: the check is in plan view |
| MECH-RANGE | For each `range_checks` item with an assumed fact, the model is built again at the low and the high end of `<key>_range`, and the listed gates must pass. One value changes at a time. A missing range gives `not_checked` | Two values at their ends at the same time. A range that is too narrow: the ranges are estimates until measured |

## Manual review (the checks cannot do this)
- Look at the iso PNG and the SVG views. Is the shape the intent? Are the ref envelopes at the correct places?
- Print orientation: which face is on the bed? Are there overhangs above 45 degrees or bridges longer than about 10 mm (estimate, not measured on the workshop printer)?
- Load path: where do the forces of a crash or a jump go? Is there a thin section between two mounts?
- Screw and tool access: can a hand reach each screw, each clip and each connector with the parts in place?
- Cable path: is there a path for each cable, with slack for the frame lift?
- Battery swap: can the owner pull the clips, lift the frame and lift the battery out, with no tool? Does a part or a `ref_` envelope sit in the battery lift-out path?
- Heat: is a part near the motor or the ESC above the `heat_limit` of `print.toml`?
- Each number in a document agrees with the config files and the report.
