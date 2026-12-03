"""Post a status comment on a PR, with the iso image of each CAD view that the PR changes.

  pr_status.py PR BODY_FILE [--dry-run]

The images come from raw.githubusercontent.com at the pushed HEAD commit, so the comment shows each view as it
was at that push. HEAD must be pushed. A view is an `<name>_iso.png` file in a `views/` folder (make views).
Standard library and the gh CLI only. Run: uv run --no-project python scripts/pr_status.py ...
"""

import argparse
import json
import subprocess
import sys


def _run(*cmd: str) -> str:
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout.strip()


def changed_views(names: list[str]) -> list[str]:
    """The iso images of the view folders in a list of changed paths."""
    return sorted(n for n in names if '/views/' in f'/{n}' and n.endswith('_iso.png'))


def body(text: str, repo: str, sha: str, images: list[str]) -> str:
    lines = [text.rstrip(), '', f'### Views at {sha[:7]}', '']
    if not images:
        lines.append('No view changed in this PR.')
    for path in images:
        lines += [f'`{path}`', '', f'![{path}](https://raw.githubusercontent.com/{repo}/{sha}/{path})', '']
    return '\n'.join(lines).rstrip() + '\n'


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description='Post a PR status comment with the changed CAD view images.')
    ap.add_argument('pr', help='PR number')
    ap.add_argument('body_file', help='Markdown file with the status text')
    ap.add_argument('--dry-run', action='store_true', help='print the comment, do not post it')
    a = ap.parse_args(argv)
    pr = json.loads(_run('gh', 'pr', 'view', a.pr, '--json', 'baseRefName,headRefOid'))
    sha = _run('git', 'rev-parse', 'HEAD')
    if pr['headRefOid'] != sha:
        print(f'pr-status: HEAD {sha[:7]} is not the head of PR {a.pr} ({pr["headRefOid"][:7]}). Push first.')
        return 1
    repo = _run('gh', 'repo', 'view', '--json', 'nameWithOwner', '-q', '.nameWithOwner')
    base = f'origin/{pr["baseRefName"]}'
    _run('git', 'fetch', '-q', 'origin', pr['baseRefName'])
    names = _run('git', 'diff', '--name-only', f'{base}...HEAD').splitlines()
    with open(a.body_file, encoding='utf-8') as f:
        text = body(f.read(), repo, sha, changed_views(names))
    if a.dry_run:
        print(text)
        return 0
    subprocess.run(['gh', 'pr', 'comment', a.pr, '--body', text], check=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
