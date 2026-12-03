"""CAD views for human viewing: the STEP file and the iso image of each CAD project, kept in git.

A view folder (for example mechanical/views) holds the views and a stamp (inputs.json). The stamp has the
sha256 of each input file (the CAD sources, git-tracked or not ignored) and of each view file.

  stamp DIR GLOB...   write DIR/inputs.json (make views runs it after it writes the views)
  check DIR...        exit 1 if an input or a view changed, is new or was removed after the stamp

Standard library only. Run: uv run --no-project python scripts/cad_views.py ...
"""

import argparse
import fnmatch
import hashlib
import json
import subprocess
import sys
from pathlib import Path

STAMP = 'inputs.json'


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _files(root: Path, globs: list[str]) -> list[str]:
    """Files of the work tree that git tracks or does not ignore, that match one of the globs."""
    out = subprocess.run(
        ['git', '-C', str(root), 'ls-files', '--cached', '--others', '--exclude-standard'],
        check=True, capture_output=True, text=True,
    ).stdout.splitlines()
    return sorted(f for f in set(out) if (root / f).is_file() and any(fnmatch.fnmatch(f, g) for g in globs))


def _views(root: Path, view_dir: str) -> dict[str, str]:
    d = root / view_dir
    return {f'{view_dir}/{p.name}': _sha(p) for p in sorted(d.iterdir()) if p.is_file() and p.name != STAMP}


def stamp(root: Path, view_dir: str, globs: list[str]) -> None:
    inputs = {f: _sha(root / f) for f in _files(root, globs)}
    data = {'globs': globs, 'inputs': inputs, 'views': _views(root, view_dir)}
    (root / view_dir / STAMP).write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')


def problems(root: Path, view_dir: str) -> list[str]:
    path = root / view_dir / STAMP
    if not path.is_file():
        return [f'{view_dir}/{STAMP}: missing']
    data = json.loads(path.read_text())
    now = {f: _sha(root / f) for f in _files(root, data['globs'])}
    out = []
    for kind, old, new in (('input', data['inputs'], now), ('view', data['views'], _views(root, view_dir))):
        for f in sorted(old.keys() | new.keys()):
            if f not in new:
                out.append(f'{kind} {f}: removed after the stamp')
            elif f not in old:
                out.append(f'{kind} {f}: new after the stamp')
            elif old[f] != new[f]:
                out.append(f'{kind} {f}: changed after the stamp')
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description='CAD views in git: write or check the input stamp.')
    ap.add_argument('--root', default='.', help='repo root (default: .)')
    sub = ap.add_subparsers(dest='cmd', required=True)
    s = sub.add_parser('stamp', help='write DIR/inputs.json')
    s.add_argument('dir')
    s.add_argument('globs', nargs='+')
    c = sub.add_parser('check', help='exit 1 if a view folder is stale')
    c.add_argument('dirs', nargs='+')
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    if a.cmd == 'stamp':
        stamp(root, a.dir, a.globs)
        return 0
    found = [f'{d}: {p}' for d in a.dirs for p in problems(root, d)]
    for line in found:
        print(f'cad-views: {line}')
    if found:
        print('cad-views: the views are stale. Run make views, then commit the view folders.')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
