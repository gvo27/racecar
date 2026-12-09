#!/usr/bin/env bash
# Make all deck images: KiCad renders, frame renders, toolpath plot, then image preparation.
# Run from the repo root through `make deck-renders`. Needs docker images rccar-kicad:local, rccar-cad:local,
# rccar-deck:local, uv, network (KiCad 3D models), and the branches mech-design-folders and rev3-milling-findings.
set -euo pipefail

DECK=docs/presentations/2026-12-progress
B="$PWD/build/deck"
U="$(id -u):$(id -g)"
KICAD=(docker run --rm --user "$U" -e HOME=/tmp -e XDG_CONFIG_HOME="$PWD/build/kicad-cfg"
       -e KICAD10_3DMODEL_DIR="$B/kicad3d" -v "$PWD:$PWD" -w "$PWD" rccar-kicad:local)
CAD=(docker run --rm --user "$U" -e HOME=/tmp -v "$PWD:$PWD" -w "$PWD" rccar-cad:local)
DECKRUN=(docker run --rm --user "$U" -v "$PWD:$PWD" -w "$PWD" rccar-deck:local)
mkdir -p "$B/kicad" "$B/kicad3d" "$B/cam"

echo "deck-renders: KiCad 3D models (kicad-packages3D, only the models the boards use)"
base=https://gitlab.com/kicad/libraries/kicad-packages3D/-/raw/master
grep -ohE '\(model "\$\{KICAD10_3DMODEL_DIR\}/[^"]+"' pcb/src/rc_power_board.kicad_pcb pcb/releases/rev1/rc_power_board.kicad_pcb \
  | sed -E 's/.*DIR\}\/([^"]+)"/\1/' | sort -u | while read -r p; do
    [ -s "$B/kicad3d/$p" ] && continue
    mkdir -p "$B/kicad3d/$(dirname "$p")"
    curl -sfL -o "$B/kicad3d/$p" "$base/$(printf %s "$p" | sed 's/,/%2C/g')" || echo "  no model: $p (render shows the footprint only)"
  done
"${CAD[@]}" python "$DECK/tools/pololu_model.py" "$B/kicad3d/pololu_d36v50fx.step"

echo "deck-renders: KiCad renders"
uv run --no-project python "$DECK/tools/board_with_models.py" pcb/src/rc_power_board.kicad_pcb "$B/board3d/rc_power_board.kicad_pcb"
uv run --no-project python "$DECK/tools/board_with_models.py" pcb/releases/rev1/rc_power_board.kicad_pcb "$B/board3d_rev1/rc_power_board.kicad_pcb"
R3="$B/board3d/rc_power_board.kicad_pcb"
R1="$B/board3d_rev1/rc_power_board.kicad_pcb"
ISO=(--quality high --rotate '-40,0,35' --zoom 0.95 --width 2400 --height 1600 --background transparent)
"${KICAD[@]}" kicad-cli pcb render "${ISO[@]}" -o "$B/kicad/rev3_iso_parts_t.png" "$R3" >/dev/null
"${KICAD[@]}" kicad-cli pcb render "${ISO[@]}" -o "$B/kicad/rev1_iso_parts_t.png" "$R1" >/dev/null
"${KICAD[@]}" kicad-cli pcb render --quality high --floor --perspective --rotate '-50,0,30' --zoom 0.9 --width 2400 \
  --height 1600 --background opaque -o "$B/kicad/rev3_iso_parts.png" "$R3" >/dev/null
"${KICAD[@]}" kicad-cli pcb render --quality high --side top --width 2400 --height 1400 --background transparent \
  -o "$B/kicad/rev3_top_parts_t.png" "$R3" >/dev/null
"${KICAD[@]}" kicad-cli pcb render --quality high --side bottom --width 2400 --height 1400 --background transparent \
  -o "$B/kicad/rev3_bottom.png" pcb/src/rc_power_board.kicad_pcb >/dev/null
"${KICAD[@]}" kicad-cli sch export svg -o "$B/kicad/sch3" pcb/src/rc_power_board.kicad_sch >/dev/null
"${KICAD[@]}" kicad-cli pcb export glb --subst-models -o "$B/kicad/rev3.glb" pcb/src/rc_power_board.kicad_pcb >/dev/null

echo "deck-renders: frame renders (worktree of mech-design-folders)"
[ -d "$B/mech" ] || git worktree add -q "$B/mech" origin/mech-design-folders
docker run --rm --user "$U" -e HOME=/tmp -e PYTHONPATH="$B/mech/mechanical/src" -v "$PWD:$PWD" -w "$B/mech" \
  rccar-cad:local python "$PWD/$DECK/tools/export_parts.py" "$B/parts"
"${DECKRUN[@]}" python "$DECK/tools/render_cad.py" "$B/parts" "$B/kicad/rev3.glb" "$B/renders"

echo "deck-renders: toolpaths (CAM file from rev3-milling-findings)"
git show origin/rev3-milling-findings:docs/pcb/releases/rev3/cam/rc_power_board.f3d > "$B/cam/rc_power_board.f3d"
uv run --no-project --python 3.14 --with matplotlib==3.11.2 python -I "$DECK/tools/plot_toolpaths.py" \
  "$B/cam/rc_power_board.f3d" "$B/cam/tp"

echo "deck-renders: prepare images"
"${DECKRUN[@]}" python "$DECK/tools/prepare_images.py"
echo "deck-renders: done. Remove the worktree when finished: git worktree remove $B/mech"
