"""Export each part of the frame_rev3 full-system view as one STL, plus a JSON manifest.

Run in the CAD image (rccar-cad:local) with PYTHONPATH=<checkout of mech-design-folders>/mechanical/src.
Usage: python export_parts.py <out_dir>. The manifest lists label, color and STL file per part.
"""

import json
import re
import sys
from pathlib import Path

from build123d import export_stl
from rccar_mech import models

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
asm, cfg = models.build("frame_rev3", {})
mod = models.module("frame_rev3")
system = mod.system_view(asm, cfg)


def leaves(shape, path=""):
    kids = getattr(shape, "children", None)
    label = getattr(shape, "label", "") or ""
    here = f"{path}/{label}" if label else path
    if kids:
        for k in kids:
            yield from leaves(k, here)
    else:
        yield here, shape


manifest = []
for i, (path, leaf) in enumerate(leaves(system)):
    name = re.sub(r"[^A-Za-z0-9_]+", "_", path.strip("/")) or f"part{i}"
    f = out / f"{i:03d}_{name}.stl"
    export_stl(leaf, str(f), tolerance=0.05, angular_tolerance=0.2)
    c = getattr(leaf, "color", None)
    manifest.append(
        {"file": f.name, "label": path, "color": list(c) if c is not None else None}
    )
(out / "manifest.json").write_text(json.dumps(manifest, indent=1))
print(f"exported {len(manifest)} parts to {out}")
