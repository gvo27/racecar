"""scripts/cad_views.py: the CAD views in git (a STEP file and an iso image) agree with their sources."""
import importlib.util
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('cad_views', ROOT / 'scripts' / 'cad_views.py')
cad_views = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cad_views)

VIEW_DIRS = ('mechanical/views', 'pcb/views')


def _repo(tmp_path):
    subprocess.run(['git', 'init', '-q', str(tmp_path)], check=True)
    (tmp_path / 'src').mkdir()
    (tmp_path / 'src' / 'part.py').write_text('a = 1\n')
    (tmp_path / 'views').mkdir()
    (tmp_path / 'views' / 'part.step').write_text('STEP\n')
    cad_views.stamp(tmp_path, 'views', ['src/**'])
    return tmp_path


def test_views_of_the_repo_are_current():
    """Each CAD view folder of the repo has a stamp, and no input or output changed after it (make views)."""
    for d in VIEW_DIRS:
        assert (ROOT / d / cad_views.STAMP).is_file(), f'{d}/{cad_views.STAMP} missing: run make views'
        assert cad_views.problems(ROOT, d) == [], f'{d} is stale: run make views'


def test_readme_shows_each_iso_image():
    for d in VIEW_DIRS:
        readme = (ROOT / d).parent / 'README.md'
        for png in (ROOT / d).glob('*_iso.png'):
            assert f'views/{png.name}' in readme.read_text(), f'{readme.relative_to(ROOT)}: no link to {png.name}'


def test_fresh_stamp_has_no_problems(tmp_path):
    repo = _repo(tmp_path)
    assert cad_views.problems(repo, 'views') == []


def test_changed_input_is_stale(tmp_path):
    repo = _repo(tmp_path)
    (repo / 'src' / 'part.py').write_text('a = 2\n')
    assert any('src/part.py' in p and 'changed' in p for p in cad_views.problems(repo, 'views'))


def test_new_and_removed_inputs_are_stale(tmp_path):
    repo = _repo(tmp_path)
    (repo / 'src' / 'new.py').write_text('b = 1\n')
    (repo / 'src' / 'part.py').unlink()
    msgs = cad_views.problems(repo, 'views')
    assert any('src/new.py' in p and 'new' in p for p in msgs)
    assert any('src/part.py' in p and 'removed' in p for p in msgs)


def test_git_ignored_file_is_not_an_input(tmp_path):
    repo = _repo(tmp_path)
    (repo / '.gitignore').write_text('__pycache__/\n')
    (repo / 'src' / '__pycache__').mkdir()
    (repo / 'src' / '__pycache__' / 'part.pyc').write_bytes(b'x')
    assert cad_views.problems(repo, 'views') == []


def test_changed_or_missing_view_is_stale(tmp_path):
    repo = _repo(tmp_path)
    (repo / 'views' / 'part.step').write_text('EDITED\n')
    assert any('views/part.step' in p for p in cad_views.problems(repo, 'views'))
    (repo / 'views' / 'part.step').unlink()
    assert any('views/part.step' in p for p in cad_views.problems(repo, 'views'))


def test_check_exit_code(tmp_path):
    repo = _repo(tmp_path)
    assert cad_views.main(['--root', str(repo), 'check', 'views']) == 0
    (repo / 'src' / 'part.py').write_text('a = 3\n')
    assert cad_views.main(['--root', str(repo), 'check', 'views']) == 1
