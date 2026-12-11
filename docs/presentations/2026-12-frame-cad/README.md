# Frame CAD deck (2026-12)

Presentation for a CAD (SolidWorks) audience: renders, model views and dimensions of frame rev1, rev2 and rev3. The spotlight is on rev3. Rev1 and rev2 are history (status: `docs/archive/mechanical/README.md`).

| File | Content |
| --- | --- |
| `skeleton.pptx` | The owner skeleton (input). `build_deck.py` does not change it |
| `frame_cad.pptx` | The deck: 15 slides. Speaker notes on the slides that the build adds or fills |
| `build_deck.py` | Deck generator (python-pptx): fills slides 3 and 4, adds slides 5 and 8 to 12, sets the order |
| `tools/drawings.py` | Drawing-style views with dimensions (hidden-line removal in build123d, matplotlib), section A-A, detail B, revision comparison |
| `tools/render_revs.py` | Shaded renders (pyvista): rev1 and rev2, rev3 underside and 3D section. Uses `../2026-12-progress/tools/render_cad.py` |
| `tools/prepare_images.py` | Trims the images into `img/` |
| `tools/renders.sh` | The full image pipeline |
| `img/` | Prepared images (all made from the models in this repo) |

The skeleton keeps its own slides (title, hardware, rev3, closeup, details, schematic, questions). The third-party images on the hardware slide: `../2026-12-progress/credits.md`.

## Rebuild

```sh
make deck-image           # once: rccar-deck:local (from the progress deck)
make cad-image            # once: rccar-cad:local
make frame-deck-renders   # drawings and renders -> img/ (worktrees in build/framedeck)
make frame-deck           # frame_cad.pptx, then the slides as images in build/framedeck/qa/
```

Model sources: frame rev1 and rev2 come from commit `e206c49^` (the commit before their archive), frame rev3 from branch `mech-design-folders`. The facts in the slides are a snapshot of 2026-12-11.

The drawings are pictures, not released drawings. The dimensions are measured on the model (bounding boxes, projected circles) or read from the design parameters. A hole in the model is the nominal diameter + `hole_comp` (`mechanical/config/print.toml`), so the M4 clearance hole (nominal 4.5 mm) shows as Ø4.7.
