# Plan: progress-update slide deck (components, CAD, software)

Status: implemented on branch `docs/progress-deck` (2026-12-08). Toolpath decode (slide 9b) works, so the Fusion fallback steps are not needed.

## Context
The owner presents a progress update in an introductory robotics class (students start programming and DC circuits). The deck shows the real components, the CAD (KiCad and frame) and the software stack, with ROS 2 emphasized, and ties each to robotics practice in industry. Slides carry titles, labels and visual media only. The owner talks over every slide. Talking points go in the speaker notes and in a separate file. The class template and rubric are suggestions. Most of the effort goes into good visuals.

Owner decisions (2026-12-08):
- Less story, more components, CAD and software. Less than 1 min per slide.
- Product photos from the web (manufacturer images), committed with a credits file (owner accepts this for the public repo).
- New clean frame renders (shaded, colored parts, no check labels, several angles).
- Talking points: speaker notes + `talking-points.md`.
- Two videos (bench test, PCB milling) = marked placeholder frames; the owner inserts the mp4 files.
- No setbacks or design-principle slides. Title fields `[Team]`, `[Names]`, `[Course]`, `[Date]`.

## Branch and files
- `git switch -c docs/progress-deck main`.
- `docs/presentations/2026-12-progress/`: `build_deck.py`, `render_cad.py`, `template.pptx` (class template copy), `img/` (own renders), `img/web/` (downloaded photos), `credits.md` (source URL per image), `talking-points.md`, `progress.pptx`.
- Make targets: `deck-renders` (CAD + KiCad renders) and `deck` (build the pptx).
- The frame model is only on `mech-design-folders` (PR #40). Renders run in a temporary `git worktree add build/deck/mech mech-design-folders`; only the PNG outputs go to the deck branch. The worktree is removed after.

## Visual sourcing (main effort)
1. **Product photos (web):** Makera Carvera (desktop CNC mill), Raspberry Pi 5, ESP32-S3-DevKitC (N16R8), Slamtec Mapper M2M1, Garmin LIDAR-Lite v4 LED, Raspberry Pi Camera Module 3, Tamiya TT-02 chassis, THW-1060 ESC, DS3225MG servo, Pololu D36V50F5, 2S LiPo. Prefer manufacturer press/product pages (raspberrypi.com, espressif.com, slamtec.com, garmin.com, tamiya.com, pololu.com). Clean background, ≥1000 px. Each image → `credits.md` (URL, owner). Pololu images partly in `docs/datasheets/` already. Logos: ROS 2 (Jazzy), micro-ROS, Docker, KiCad, FreeRTOS, GitHub Actions, build123d.
2. **KiCad renders** (`rccar-kicad:local`, same `KICAD_RUN` as `make pcb-views`, Makefile:275):
   - rev3 board `kicad-cli pcb render --quality high` top iso, top flat, bottom flat (bare-copper milling look), 2400 px, transparent background.
   - Schematic `kicad-cli sch export svg` of `pcb/src/rc_power_board.kicad_sch` → PNG (cairosvg or rsvg in the image), cropped to the regulator section and the full sheet.
   - rev1 board render (same arguments) for a rev1 → rev3 side-by-side.
   - Board 3D export `kicad-cli pcb export glb` for the system render (step 3).
   - Check at build: 3D models of the Pololu modules and connectors resolve; if a model is missing, the render shows the footprint only (acceptable, note it).
3. **Frame renders** (new `render_cad.py`):
   - Step A, CAD image (`rccar-cad:local`): import the per-part STEP files in `mechanical/src/frame_rev3/views/` (deck, anchors front/rear, latch, system) with build123d, export one STL per part.
   - Step B, renderer: `python:3.13-slim` container + `libosmesa6`/`libgl1` + `pyvista` (pin at build after an upstream check) offscreen. Smooth shading, per-part colors (deck, anchors, latch, board GLB, chassis envelope as light ghost), soft shadows / SSAO, white or transparent background, 2400 px.
   - Views: hero iso of the full system; top view; exploded view (parts offset in Z); rangefinder seat close-up; battery lift-out path (battery envelope highlighted).
4. **Native diagrams** (python-pptx shapes, editable, in template colors): power tree, PWM waveform, ROS 2 concept, software stack layers, ROS 2 node graph, supervisor state machine, roadmap.
- No lidar maps from `logs/` (private floor plans).

## Slide list (18 main slides incl. 9b + 1 backup, ~27 s each, ~8 min)
Owner revision 2026-12-08: old slides 16 (Safety Supervisor), 17 (Dev Toolchain), 19 (Status) dropped; Makera Carvera picture added to the milling slide; new "Next" slide; Q&A slide with suggested questions. Second revision: 9b Toolpaths (best effort) added; no planned nodes on the ROS 2 graph; Bench Test moved after Q&A as a backup slide. Main talk = 18 slides (1-15 + 9b, then 16 Next, 17 Q&A); backup = Bench Test. Numbers in the table below are the final order labels.

Assumption: the owner's "slide 10" means the milling slide (old #9), because the Carvera is the lab mill. If it means the frame slide, move the image.
| # | Title | Visual |
|---|---|---|
| 1 | Autonomous RC Car | hero system render; team placeholders |
| 2 | Hardware at a Glance | photo grid of all parts, name labels |
| 3 | Two Computers | Pi 5 photo ("ROS 2 Jazzy · Docker") + ESP32-S3 photo ("FreeRTOS · micro-ROS · PWM"), link arrow "USB serial" |
| 4 | Sensors | Mapper LiDAR + LIDAR-Lite v4 + Raspberry Pi Camera Module 3 photos; small 360° scan sketch vs single beam vs camera field of view |
| 5 | PWM Signals | signal-focused visuals (the owner shows the physical ESC/servo as a prop, so no part photos here): large PWM waveform with pulse width 1 ms / 1.5 ms / 2 ms mapped to servo angle (left / center / right) and throttle (reverse / stop / forward), 20 ms period marked; signal path strip ESP32 GPIO4/GPIO5 → servo / ESC. Pulse values verified against `tuning.toml` / firmware before use |
| 6 | Power Architecture | native power tree (2S LiPo → F1 15 A → U1/U2 D36V50F5, U3 AP2112K-3.3, ESC BEC → servo) + Pololu photo |
| 7 | Schematic | schematic export; small KiCad logo in a side corner (the owner names KiCad verbally) |
| 8 | Power Board | rev3 raytraced iso + bottom copper; small rev1 inset; same small KiCad logo position as slide 7 |
| 9 | PCB Milling | VIDEO placeholder (large) + Makera Carvera product image (web, makera.com) as a side inset |
| 9b | Toolpaths (best effort) | toolpath plot of the rev3 lab CAM file `docs/pcb/releases/rev3/cam/rc_power_board.f3d` (branch `rev3-milling-findings`): one color per operation (isolation contours, drills, face) over the board outline, F.Cu and B.Cu side by side. Method: new `plot_toolpaths.py` unzips the `.f3d`, reads the operation names from the CAM XML (`theIronDoc.irondoc`) and the toolpath float data (same decode approach as the cam README "decoded" values and the lab example `docs/techctcarvera/example/demo_toolpaths_setupB.png`), plots with matplotlib. Timebox ~1 h. If the decode fails: keep slide 9b as a VIDEO placeholder frame "Toolpath simulation", put `docs/pcb/releases/rev3/cam/preview.png` as an inset on slide 9, and add a short PR-body section "Record the toolpath simulation (Fusion, Windows 11)" with click steps: open `rc_power_board.f3d`, switch to the Manufacture workspace, select the setup (Setup5 F.Cu, then Setup3 B.Cu) in the browser, open Simulate (Actions panel; or Simulate with Machine), set the display options (toolpath, tool, stock), play the animation and set the speed. Verify the menu names against the current Autodesk Fusion help before writing them; the owner records the screen. Note in talking points: this CAM is of the failed run F-005 |
| 10 | Frame (build123d) | hero frame render |
| 11 | Frame Details | exploded + rangefinder seat + battery path (3-up) |
| 12 | Full System | frame + board + chassis render, top + iso |
| 13 | What Is ROS 2? | nodes / topics / services diagram + logos of ROS 2 users (verified by web search at build, e.g. Autoware, Nav2) |
| 14 | Software Stack | layers: FreeRTOS + micro-ROS (ESP32) → micro-ROS agent → ROS 2 Jazzy DDS → our nodes → Docker on Pi 5; ROS 2 layer dominant |
| 15 | ROS 2 Graph | nodes `teleop`, `supervisor`, `mcu_bridge`, ESP32, `mapper_driver`, `robot_state_publisher`; topics `/rccar/cmd/admin`, `/rccar/mcu/drive`, `/rccar/mcu/telemetry`, `/rccar/rangefinder/range`, `/rccar/lidar/scan` (built nodes only, no planned nodes) |
| 16 | Next: Simulation and Goals | left: sim training (racecar-sim: same ROS 2 nodes, virtual ESP32 + LiDAR; Gazebo/sim screenshot if the sim repo has one, else native diagram "sim → train → car"). Right: goal icon tiles: trajectory optimization (racing line sketch), semantic SLAM (labeled map sketch), obstacle avoidance (car + obstacle + path), sensor fusion, object detection. Labels only |
| 17 | Questions? | "Questions?" large + small "Ask about" chips for skipped topics: safety supervisor and failsafe, micro-ROS on the ESP32, Docker, agent harness, power budget and fuses, PCB milling process, rangefinder mount design. Background: hero render, dimmed |
| 18 | Bench Test (backup) | VIDEO placeholder (full slide), after Q&A; shown only if time allows |

Facts source (dated snapshot 2026-12-08; docs stay the owners): `docs/hardware.md`, `pcb/src/bom.csv`, `firmware/esp32/include/pins.h`, `docs/interfaces/sensor_contract.md`, `.claude/rules/supervisor.md`, `ros2_ws/src/rccar_supervisor/**/arbiter.py`, `tuning.toml`, `deploy/car/compose.yaml`, status READMEs. PWM pulse widths and industry claims: verify against source before they go on a slide.

## Build
- `build_deck.py` (python-pptx 1.0.2 via `uv run --no-project --with`): open `template.pptx`, delete its 15 slides, build on its layouts (`DARK_TITLE` title + Q&A, `DARK_CONTENT` video slides, `CONTENT` rest), template theme colors and fonts. Images placed with aspect-correct fit. Speaker notes = 3-5 talking-point bullets each; the same bullets written to `talking-points.md`.

## Verification
1. `slide_text.py`: 19 slides (18 + backup; 18 if 9b is dropped), no template prompts, notes on each.
2. `validate.py progress.pptx --original template.pptx`.
3. Visual QA: render in a throwaway `debian:13` container with `libreoffice-impress` + `poppler-utils` → PNG per slide in the scratchpad; inspect each (overflow, overlap, contrast, image resolution, ≤ ~8 words besides labels). Fallback: the owner opens it in PowerPoint.
4. Each render inspected by eye (correct part, no clipped geometry, colors readable on a projector).
5. `make checks` passes. Commit (author Claude), push, draft PR with the template body; bench checklist: open in PowerPoint, insert both videos, rehearse to 8 min.
