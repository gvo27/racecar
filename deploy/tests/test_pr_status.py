"""scripts/pr_status.py: the status comment of a PR shows the changed CAD view images."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('pr_status', ROOT / 'scripts' / 'pr_status.py')
pr_status = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pr_status)

SHA = '0123456789abcdef0123456789abcdef01234567'


def test_only_iso_images_of_view_folders():
    names = [
        'mechanical/src/frame_rev3/views/frame_rev3_iso.png',
        'mechanical/src/frame_rev3/views/frame_rev3.step',
        'pcb/views/src_iso.png',
        'docs/pcb/power_architecture.png',
        'mechanical/src/rccar_mech/render.py',
    ]
    assert pr_status.changed_views(names) == [
        'mechanical/src/frame_rev3/views/frame_rev3_iso.png',
        'pcb/views/src_iso.png',
    ]


def test_body_embeds_each_image_at_the_commit():
    text = pr_status.body('Status: done.\n', 'o/r', SHA, ['pcb/views/src_iso.png'])
    assert text.startswith('Status: done.')
    assert '### Views at 0123456' in text
    assert f'![pcb/views/src_iso.png](https://raw.githubusercontent.com/o/r/{SHA}/pcb/views/src_iso.png)' in text


def test_body_without_a_changed_view_says_so():
    assert 'No view changed in this PR.' in pr_status.body('x', 'o/r', SHA, [])
