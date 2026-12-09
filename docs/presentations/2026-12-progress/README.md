# Progress-update deck (2026-12)

Class presentation: components, CAD (KiCad and frame) and software (ROS 2). Built from the class template `template.pptx`.

| File | Content |
| --- | --- |
| `progress.pptx` | The deck: 18 main slides + 1 backup (Bench Test). Speaker notes on each slide |
| `talking-points.md` | The speaker notes as one file |
| `credits.md` | Source and owner of each third-party image |
| `build_deck.py` | Deck generator (python-pptx) |
| `tools/` | Image tools: Docker image, KiCad part model, frame export and render, toolpath plot, image preparation |
| `img/` | Prepared images; `img/web/` = downloaded images |

## Before the presentation

1. Open `progress.pptx` in PowerPoint.
2. Slide 9 (PCB Milling) and slide 19 (Bench Test): select the dashed frame, then use Insert > Video > This Device. Delete the frame after you insert the video.
3. Slide 1: replace `[Team]`, `[Names]`, `[Course]` and `[Date]`.

## Rebuild

Facts in the slides are a snapshot of 2026-12-08. The repo docs stay the owners of the facts.

```sh
make deck-image     # once: build rccar-deck:local (renderer, python-pptx, LibreOffice)
make deck-renders   # KiCad renders, frame renders, toolpath plot, image preparation
make deck           # build progress.pptx and talking-points.md, then render the slides to build/deck/qa/
```

`make deck-renders` needs the branches `mech-design-folders` (frame model) and `rev3-milling-findings` (CAM file). It makes a temporary worktree in `build/deck/mech`.

The toolpath plot is a heuristic decode of the Fusion binary toolpath data. It is a picture only. Do not use it for machining.
