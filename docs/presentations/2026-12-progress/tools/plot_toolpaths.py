"""Plot the toolpaths of a Fusion CAM file (.f3d) for the deck (heuristic decode, visual only).

The .f3d is a zip (zstd members: Python >= 3.14). Each Toolpath[Active]/Iron.Toolpath/<id>.toolpath
holds binary move records; <id> is the operation object id in Iron.Document/theIronDoc.irondoc.
Decoded record types (heuristic, from the byte patterns):
  'l' + 9 float32: 3D segment (start xyz, end xyz, axis)          (ramps, helixes)
  'd' + 3 float32 + u32 2: start of a 2D chain at height z
  'e' + 9 float32 + u32 2: start of a 2D chain (start xyz, xyz, axis)
  'o' + 2 float32: line to x, y          (inside a 2D chain)
  'p' / 'q' + 4 float32: arc (one pair = end, one pair = center); drawn as a line to the end
Drill and bore files: the hole positions after 'd' / 'k' records.
Not a CAM reader: never use the output for machining.

Usage: python plot_toolpaths.py <file.f3d> <out_prefix>  ->  <out_prefix>_<setup>.png per setup
"""

import struct
import sys
import tempfile
import zipfile
from pathlib import Path
from xml.etree import ElementTree

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

CUT_Z_MAX = 3.0  # mm: chains above this height are rapids / retracts
ARC_END = 0  # index of the arc pair used as the end point (0 or 1)


def f32(b: bytes, k: int, n: int) -> tuple[float, ...]:
    return struct.unpack_from(f"<{n}f", b, k)


def _ok(*v: float) -> bool:
    return all(abs(t) < 500 for t in v)


def chains(b: bytes):
    """Yield polylines [(x, y, z), ...] of the 2D chains and 3D segments in one toolpath file."""
    k, n = 0, len(b)
    while k < n - 41:
        c = b[k]
        if c == 0x6C:
            v = f32(b, k + 1, 9)
            if _ok(*v) and abs(v[6] ** 2 + v[7] ** 2 + v[8] ** 2 - 1) < 1e-3:
                yield [v[0:3], v[3:6]]
                k += 37
                continue
        if c == 0x64 and b[k + 13 : k + 17] == b"\x02\x00\x00\x00":
            body = k + 17
        elif c == 0x65 and b[k + 37 : k + 41] == b"\x02\x00\x00\x00":
            body = k + 41
        else:
            k += 1
            continue
        start = f32(b, k + 1, 3)
        if not _ok(*start):
            k += 1
            continue
        z = start[2]
        line = [start]
        while body < n - 17:
            op = b[body]
            if op == 0x6F:
                x, y = f32(b, body + 1, 2)
                body += 9
            elif op in (0x70, 0x71):
                v = f32(b, body + 1, 4)
                x, y = v[2 * ARC_END], v[2 * ARC_END + 1]
                body += 17
            else:
                break
            if not _ok(x, y):
                break
            line.append((x, y, z))
        if len(line) > 1:
            yield line
        k = max(body, k + 1)


def holes(b: bytes) -> list[tuple[float, float]]:
    pts = set()
    for k in range(1, len(b) - 12):
        if b[k - 1] in (0x64, 0x6B):
            x, y, z = f32(b, k, 3)
            if 0.5 < abs(x) < 250 and 0.5 < abs(y) < 200 and -5 < z < 30:
                pts.add((round(x, 2), round(y, 2)))
    return sorted(pts)


def operations(doc: Path) -> tuple[dict[str, tuple[str, str, str]], dict[str, str]]:
    """Return (toolpath file -> (operation name, strategy, setup id), setup id -> setup name)."""
    ops, setups = {}, {}
    for el in ElementTree.parse(doc).getroot().iter():
        strat, oid = el.get("strategy"), el.get("id")
        if not (strat and oid):
            continue
        if strat == "setup":
            setups[oid] = el.get("displayName", oid)
        elif strat not in ("setups", "nc_program", "nc_programs"):
            ops[f"{oid}.toolpath"] = (
                el.get("displayName", strat),
                strat,
                el.get("parent", "?"),
            )
    return ops, setups


def main(f3d: str, prefix: str) -> int:
    colors = {
        "pocket2d": ["#1b4f9c", "#1f8a9e"],
        "drill": ["#d64545"],
        "bore": ["#f28c28"],
    }
    with tempfile.TemporaryDirectory() as tmp:
        zipfile.ZipFile(f3d).extractall(tmp)
        base = Path(tmp) / "Toolpath[Active]"
        ops, setups = operations(base / "Iron.Document" / "theIronDoc.irondoc")
        by_setup: dict[str, list[Path]] = {}
        for p in sorted(
            (base / "Iron.Toolpath").glob("*.toolpath"), key=lambda p: int(p.stem)
        ):
            by_setup.setdefault(ops.get(p.name, ("", "", "?"))[2], []).append(p)
        for sid, files in by_setup.items():
            fig, ax = plt.subplots(figsize=(16, 9), dpi=150)
            used: dict[str, int] = {}
            for p in files:
                name, strat, _ = ops.get(p.name, (p.stem, "?", sid))
                pal = colors.get(strat, ["#7f7f7f"])
                col = pal[used.get(strat, 0) % len(pal)]
                used[strat] = used.get(strat, 0) + 1
                b = p.read_bytes()
                if strat in ("drill", "bore"):
                    pts = holes(b)
                    ax.scatter(
                        [q[0] for q in pts],
                        [q[1] for q in pts],
                        s=30,
                        color=col,
                        zorder=3,
                    )
                    print(setups.get(sid, sid), p.name, name, strat, "holes", len(pts))
                    continue
                n = 0
                for line in chains(b):
                    if max(q[2] for q in line) > CUT_Z_MAX:
                        continue
                    ax.plot(
                        [q[0] for q in line],
                        [q[1] for q in line],
                        "-",
                        lw=1.3,
                        color=col,
                    )
                    n += 1
                print(setups.get(sid, sid), p.name, name, strat, "chains", n)
            ax.set_aspect("equal")
            ax.axis("off")
            out = f"{prefix}_{setups.get(sid, sid).replace(' ', '_')}.png"
            fig.savefig(out, bbox_inches="tight", transparent=True)
            plt.close(fig)
            print("wrote", out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
