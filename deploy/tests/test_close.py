"""scripts/close.py: plans, the session log and the local plugin enables (template: skill setup-shop)."""
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('close', ROOT / 'scripts' / 'close.py')
close = importlib.util.module_from_spec(spec)
spec.loader.exec_module(close)


def _plan(repo, name, status):
    plans = repo / 'docs' / 'plans'
    plans.mkdir(parents=True, exist_ok=True)
    (plans / name).write_text(f'# Plan\n\nStatus: {status}\n')


def test_done_plan_in_docs_plans_is_reported(tmp_path):
    _plan(tmp_path, '2026-01-01-a.md', 'done')
    _plan(tmp_path, '2026-01-02-b.md', 'active')
    lines = []
    assert close.done_plans(tmp_path, lines) == 1
    assert len(lines) == 1 and 'docs/plans/2026-01-01-a.md' in lines[0]


def test_no_plans_folder(tmp_path):
    lines = []
    assert close.done_plans(tmp_path, lines) == 0 and not lines


def test_done_plan_folder_is_reported(tmp_path):
    _plan_folder(tmp_path, 'done')
    lines = []
    assert close.done_plans(tmp_path, lines) == 1
    assert 'docs/plans/2026-01-01-a' in lines[0]


# ---- session log of an active plan folder -------------------------------------------------
def _plan_folder(repo, status):
    folder = repo / 'docs' / 'plans' / '2026-01-01-a'
    folder.mkdir(parents=True)
    (folder / 'README.md').write_text(f'# Plan\n\nStatus: {status}\n')
    return folder


def _unlogged(repo, monkeypatch, progress_changed):
    """Run the check after a session with one commit. Git is the mocked boundary."""
    stamp = repo / 'stamp'
    stamp.write_text('')

    def out(_repo, *args):
        if '--' not in args:
            return 'abc123'  # the session made a commit
        return 'abc123' if progress_changed else ''

    monkeypatch.setattr(close, 'stamp_path', lambda _repo: stamp)
    monkeypatch.setattr(close, 'out', out)
    lines = []
    return close.unlogged_sessions(repo, lines), lines


def test_session_without_a_log_entry_is_reported(tmp_path, monkeypatch):
    (_plan_folder(tmp_path, 'active') / 'progress.md').write_text('# Progress\n')
    code, lines = _unlogged(tmp_path, monkeypatch, progress_changed=False)
    assert code == 1 and 'progress.md has no entry' in lines[0]


def test_missing_progress_file_is_reported(tmp_path, monkeypatch):
    _plan_folder(tmp_path, 'active')
    code, lines = _unlogged(tmp_path, monkeypatch, progress_changed=False)
    assert code == 1 and 'progress.md is missing' in lines[0]


def test_logged_session_passes(tmp_path, monkeypatch):
    (_plan_folder(tmp_path, 'active') / 'progress.md').write_text('# Progress\n')
    assert _unlogged(tmp_path, monkeypatch, progress_changed=True) == (0, [])


# ---- session-only plugin enables (local scope) --------------------------------------------
def _local_settings(repo, text):
    path = repo / '.claude' / 'settings.local.json'
    path.parent.mkdir()
    path.write_text(text)
    return path


def test_drops_local_enables_and_keeps_disables_and_other_keys(tmp_path):
    path = _local_settings(tmp_path, json.dumps({
        'enabledPlugins': {'plugin-dev@x': True, 'kicad-happy@kicad-happy': False},
        'permissions': {'allow': ['Bash(ls)']}}))
    lines = []
    assert close.drop_local_plugins(tmp_path, lines) == 0
    assert json.loads(path.read_text()) == {
        'enabledPlugins': {'kicad-happy@kicad-happy': False}, 'permissions': {'allow': ['Bash(ls)']}}
    assert 'plugin-dev@x' in lines[0]


def test_no_file_or_no_plugins_changes_nothing(tmp_path):
    lines = []
    assert close.drop_local_plugins(tmp_path, lines) == 0
    path = _local_settings(tmp_path, '{"permissions": {}}')
    assert close.drop_local_plugins(tmp_path, lines) == 0
    assert path.read_text() == '{"permissions": {}}' and not lines


def test_invalid_local_settings_are_reported_and_not_changed(tmp_path):
    path = _local_settings(tmp_path, '{not json')
    lines = []
    assert close.drop_local_plugins(tmp_path, lines) == 1
    assert path.read_text() == '{not json' and lines[0].startswith('TODO')
