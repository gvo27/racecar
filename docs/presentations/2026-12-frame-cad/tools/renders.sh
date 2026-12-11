#!/usr/bin/env bash
# Make all images of the frame CAD deck: drawings, part export, renders, then image preparation.
# Run from the repo root through `make frame-deck-renders`. Needs docker images rccar-cad:local and rccar-deck:local.
# Frame rev1 and rev2: the commit before their archive (e206c49^). Frame rev3: branch mech-design-folders.
set -euo pipefail

DECK=docs/presentations/2026-12-frame-cad
TOOLS=docs/presentations/2026-12-progress/tools
B="$PWD/build/framedeck"
U="$(id -u):$(id -g)"
OLD_REV=e206c49^
NEW_REV=origin/mech-design-folders
mkdir -p "$B"

cad() {  # cad <worktree> <script> <args...>: run a python script in the CAD image with the model code of <worktree>
  local wt="$1"; shift
  docker run --rm --user "$U" -e HOME=/tmp -e MPLCONFIGDIR=/tmp -e PYTHONPATH="$wt/mechanical/src" \
    -v "$PWD:$PWD" -w "$wt/mechanical" rccar-cad:local python "$@" 2>&1 | { grep -v Fontconfig || true; }
}

echo "frame-deck-renders: worktrees"
[ -d "$B/old" ] || git worktree add -q "$B/old" "$OLD_REV"
[ -d "$B/mech" ] || git worktree add -q "$B/mech" "$NEW_REV"

echo "frame-deck-renders: drawings and part export"
for m in frame_rev1 frame_rev2; do
  cad "$B/old" "$PWD/$DECK/tools/drawings.py" "$m" "$B/draw"
  cad "$B/old" "$PWD/$TOOLS/export_parts.py" "$B/parts_${m#frame_}" "$m"
done
cad "$B/mech" "$PWD/$DECK/tools/drawings.py" frame_rev3 "$B/draw"
cad "$B/mech" "$PWD/$TOOLS/export_parts.py" "$B/parts_rev3"
cad "$B/mech" "$PWD/$DECK/tools/drawings.py" compare "$B/draw"

echo "frame-deck-renders: renders and image preparation"
DECKRUN=(docker run --rm --user "$U" -v "$PWD:$PWD" -w "$PWD" rccar-deck:local)
"${DECKRUN[@]}" python "$DECK/tools/render_revs.py" "$B/parts_rev1" "$B/parts_rev2" "$B/parts_rev3" \
  "$B/draw/section_parts" "$B/renders"
"${DECKRUN[@]}" python "$DECK/tools/prepare_images.py"
echo "frame-deck-renders: done. Remove the worktrees when finished: git worktree remove $B/old; git worktree remove $B/mech"
