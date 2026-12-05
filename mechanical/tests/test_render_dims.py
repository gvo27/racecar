"""render: labeled dimensions over the iso view (the owner checks a proposal from the image)."""

import numpy as np
import pytest
from build123d import Box

from rccar_mech import render


def test_dimension_line_is_the_projected_offset_points():
    d = render.Dim((0, 0, 0), (10, 0, 0), "10.0", (0, 0, 5))
    eye = (0.0, -1.0, 0.0)  # front view: right = +X, up = +Z
    (p,) = render.project_dims([d], eye)
    l0, l1 = p["line"]
    assert l0 == pytest.approx([0, 5]) and l1 == pytest.approx([10, 5])
    assert p["ext"][1][0] == pytest.approx([10, 0])
    assert p["label"] == pytest.approx([5, 5]) and p["text"] == "10.0"


def test_projected_length_of_a_dimension_along_the_view_direction_is_zero():
    d = render.Dim((0, 0, 0), (0, 7, 0), "hidden")
    (p,) = render.project_dims([d], (0.0, -1.0, 0.0))
    assert np.linalg.norm(p["line"][1] - p["line"][0]) == pytest.approx(0.0)


def test_iso_png_with_dims_writes_the_image(tmp_path):
    out = render.iso_png(Box(10, 10, 10), tmp_path / "b_iso.png", dims=[render.Dim((-5, -5, 5), (5, -5, 5), "10")])
    assert out.stat().st_size > 1000


def test_shift_moves_only_the_label():
    d = render.Dim((0, 0, 0), (10, 0, 0), "s", (0, 0, 5), (0, 0, 3))
    (p,) = render.project_dims([d], (0.0, -1.0, 0.0))
    assert p["label"] == pytest.approx([5, 8]) and p["line"][0] == pytest.approx([0, 5])
