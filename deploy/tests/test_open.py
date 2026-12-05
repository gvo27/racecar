"""scripts/open.py: the smoke step and the plan lines of make open (template: skill setup-shop)."""
import importlib.util
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('open_session', ROOT / 'scripts' / 'open.py')
open_session = importlib.util.module_from_spec(spec)
spec.loader.exec_module(open_session)


def _smoke(tmp_path, monkeypatch, code):
    """Run the smoke step with a fake make (the process boundary) that exits with code."""
    calls = []

    def run(cmd, cwd=None, timeout=None):
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, code, '', '1 failed')

    monkeypatch.setattr(open_session, 'run', run)
    lines = []
    return open_session.run_smoke(tmp_path, lines), lines, calls


def test_repo_makefile_has_the_smoke_target():
    assert open_session.SMOKE_TARGET.search((ROOT / 'Makefile').read_text())


def test_smoke_failure_fails_open(tmp_path, monkeypatch):
    (tmp_path / 'Makefile').write_text('smoke: checks\n')
    ok, lines, calls = _smoke(tmp_path, monkeypatch, 2)
    assert ok is False and calls == [['make', '-s', 'smoke']]
    assert lines[0].startswith('FAIL') and '1 failed' in lines[0]


def test_smoke_pass(tmp_path, monkeypatch):
    (tmp_path / 'Makefile').write_text('smoke: checks\n')
    ok, lines, _ = _smoke(tmp_path, monkeypatch, 0)
    assert ok is True and lines[0].startswith('OK')


def test_no_smoke_target_runs_nothing(tmp_path, monkeypatch):
    (tmp_path / 'Makefile').write_text('checks:\n')
    ok, lines, calls = _smoke(tmp_path, monkeypatch, 2)
    assert ok is True and not lines and not calls


def test_plan_folder_shows_the_active_feature_and_the_next_step(tmp_path):
    plan = tmp_path / 'docs' / 'plans' / '2026-01-01-a'
    plan.mkdir(parents=True)
    (plan / 'README.md').write_text('# Plan\n\nStatus: active\n')
    (plan / 'features.json').write_text(json.dumps({'features': [
        {'id': 'one', 'status': 'passing'}, {'id': 'two', 'status': 'not_started'},
        {'id': 'three', 'status': 'in_progress'}]}))
    (plan / 'progress.md').write_text('## Current state\n- Next step: measure the bolt\n')
    (plan.parent / '2026-01-02-b.md').write_text('# Plan\n\nStatus: done\n')
    lines = []
    open_session.show_plans(tmp_path, lines)
    assert len(lines) == 1
    assert 'three (in_progress)' in lines[0] and 'measure the bolt' in lines[0]
