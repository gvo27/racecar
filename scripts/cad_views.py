"""CAD views for human viewing: the STEP file and the iso image of each CAD project, kept in git.

A view folder (for example mechanical/src/frame_rev3/views) holds the views and a stamp (inputs.json). The stamp has the
sha256 of each input file (the CAD sources, git-tracked or not ignored) and of each view file.

  stamp DIR GLOB...   write DIR/inputs.json (make views runs it after it writes the views). A glob that starts
                      with ! excludes the files that it matches. The files of DIR are never inputs.
  check [DIR...]      exit 1 if an input or a view changed, is new or was removed after the stamp. Without DIR:
                      each view folder of the repo (a views/ folder with a file)

Standard library only. Run: uv run --no-project python scripts/cad_views.py ...
"""

import argparse
import fnmatch
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

STAMP = 'inputs.json'


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _tree(root: Path) -> set[str]:
    """Files of the work tree that git tracks or does not ignore."""
    out = subprocess.run(
        ['git', '-C', str(root), 'ls-files', '--cached', '--others', '--exclude-standard'],
        check=True, capture_output=True, text=True,
    ).stdout.splitlines()
    return {f for f in out if (root / f).is_file()}


def _files(root: Path, globs: list[str], view_dir: str) -> list[str]:
    """Files of the work tree that match a glob and no !glob, outside view_dir."""
    take = [g for g in globs if not g.startswith('!')]
    drop = [g[1:] for g in globs if g.startswith('!')] + [f'{view_dir}/*']
    return sorted(
        f for f in _tree(root)
        if any(fnmatch.fnmatch(f, g) for g in take) and not any(fnmatch.fnmatch(f, g) for g in drop)
    )


def view_dirs(root: Path) -> list[str]:
    """Each view folder of the repo: a views/ folder with a file (a folder without its stamp is stale)."""
    return sorted({str(Path(f).parent) for f in _tree(root) if Path(f).parent.name == 'views'})


def _norm(view_dir: str) -> str:
    """One spelling of a view folder: relative, without ./ and without a trailing slash."""
    return os.path.normpath(view_dir)


def _views(root: Path, view_dir: str) -> dict[str, str]:
    d = root / view_dir
    return {f'{view_dir}/{p.name}': _sha(p) for p in sorted(d.iterdir()) if p.is_file() and p.name != STAMP}


def stamp(root: Path, view_dir: str, globs: list[str]) -> None:
    view_dir = _norm(view_dir)
    inputs = {f: _sha(root / f) for f in _files(root, globs, view_dir)}
    data = {'globs': globs, 'inputs': inputs, 'views': _views(root, view_dir)}
    (root / view_dir / STAMP).write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')


def problems(root: Path, view_dir: str) -> list[str]:
    view_dir = _norm(view_dir)
    path = root / view_dir / STAMP
    if not path.is_file():
        return [f'{view_dir}/{STAMP}: missing']
    data = json.loads(path.read_text())
    now = {f: _sha(root / f) for f in _files(root, data['globs'], view_dir)}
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
    c = sub.add_parser('check', help='exit 1 if a view folder is stale (default: each view folder)')
    c.add_argument('dirs', nargs='*')
    a = ap.parse_args(argv)
    root = Path(a.root).resolve()
    if a.cmd == 'stamp':
        stamp(root, a.dir, a.globs)
        return 0
    found = [f'{d}: {p}' for d in a.dirs or view_dirs(root) for p in problems(root, d)]
    for line in found:
        print(f'cad-views: {line}')
    if found:
        print('cad-views: the views are stale. Run make views, then commit the view folders.')
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
