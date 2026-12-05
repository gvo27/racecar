"""End to end on the test bracket: build, acceptance, export, report, diff, CLI exit codes."""

import json

import pytest

from rccar_mech import checks, cli, diff, export, models


@pytest.fixture(scope="module")
def bracket():
    return models.build("test_bracket")


def test_model_registry():
    assert "test_bracket" in models.names()
    with pytest.raises(KeyError):
        models.build("nope")


def test_bracket_dimensions_and_holes(bracket):
    asm, cfg = bracket
    bb = asm.bounding_box().size
    assert (bb.X, bb.Y, bb.Z) == pytest.approx((cfg["length"], cfg["width"], cfg["thickness"]))
    assert len(asm.solids()) == 1
    assert models.acceptance("test_bracket", asm, cfg) == []


def test_parameter_change_moves_the_holes():
    asm, cfg = models.build("test_bracket", overrides={"hole_spacing": 30.0})
    assert models.acceptance("test_bracket", asm, cfg) == []
    xs = sorted(round(h.x, 3) for h in checks.holes(asm))
    assert xs == [-15.0, 15.0]


def test_export_writes_every_file(tmp_path, bracket):
    asm, _ = bracket
    out = export.write_all(asm, tmp_path, "test_bracket", stl_tolerance=0.01, previews=True)
    assert out["stl"][0].stat().st_size > 0
    for key in ("step", "svg_top", "svg_front", "svg_side", "svg_iso", "png_iso"):
        assert out[key].exists() and out[key].stat().st_size > 0, key


def test_export_writes_one_step_per_printed_part(tmp_path):
    """Owner 2026-12-03: one STEP for each printed part (to print it alone) and one STEP of the whole assembly."""
    from build123d import Box, Compound, Pos, import_step

    a, b = Box(10, 10, 4), Pos(30, 0, 0) * Box(5, 5, 5)
    a.label, b.label = "deck", "anchor_front"
    asm = Compound(children=[a, b], label="toy")
    out = export.write_all(asm, tmp_path, "toy", stl_tolerance=0.05, stl_parts=[a, b])
    assert out["step"].name == "toy.step"
    assert [p.name for p in out["step_parts"]] == ["toy_deck.step", "toy_anchor_front.step"]
    for path, part in zip(out["step_parts"], (a, b), strict=True):
        got = import_step(path)
        assert len(got.solids()) == 1 and got.volume == pytest.approx(part.volume, rel=1e-6)


def test_cli_build_and_check(tmp_path):
    assert cli.main(["build", "test_bracket", "--out", str(tmp_path)]) == 0
    assert cli.main(["check", "test_bracket", "--out", str(tmp_path)]) == 0
    rep = json.loads((tmp_path / "report.json").read_text())
    assert rep["model"] == "test_bracket"
    assert rep["errors"] == 0
    assert len(rep["holes"]) == 2
    assert rep["mass_g"] > 0
    assert "print.toml" in " ".join(rep["assumed"])


def test_cli_check_fails_on_a_stale_step(tmp_path):
    assert cli.main(["build", "test_bracket", "--out", str(tmp_path)]) == 0
    other = tmp_path / "other"
    assert cli.main(["build", "test_bracket", "--out", str(other), "--set", "length=50"]) == 0
    (other / "test_bracket.step").replace(tmp_path / "test_bracket.step")
    assert cli.main(["check", "test_bracket", "--out", str(tmp_path)]) == 1


def test_diff_reports_changes(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    cli.main(["build", "test_bracket", "--out", str(a)])
    cli.main(["build", "test_bracket", "--out", str(b), "--set", "hole_spacing=30"])
    d = diff.diff(a / "test_bracket.step", b / "test_bracket.step")
    assert d["volume_delta"] == pytest.approx(0, abs=1e-3)
    assert len(d["holes_removed"]) == 2 and len(d["holes_added"]) == 2
    assert diff.diff(a / "test_bracket.step", a / "test_bracket.step")["same"]


def test_printed_copy_keeps_the_model_tree(bracket):
    asm, _ = bracket
    before = [p.label for p in checks.parts(asm)]
    pr = cli.printed(asm)
    assert [p.label for p in checks.parts(asm)] == before
    assert [p.label for p in checks.parts(pr)] == before


def test_cli_diff_exit_code(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    cli.main(["build", "test_bracket", "--out", str(a), "--no-previews"])
    cli.main(["build", "test_bracket", "--out", str(b), "--no-previews", "--set", "length=50"])
    assert cli.main(["diff", str(a / "test_bracket.step"), str(a / "test_bracket.step")]) == 0
    assert cli.main(["diff", str(a / "test_bracket.step"), str(b / "test_bracket.step")]) == 1


def test_cli_bad_input_exits_2(tmp_path):
    assert cli.main(["build", "test_bracket", "--out", str(tmp_path), "--set", "length=abc"]) == 2


def test_check_prints_cog_and_top_height(tmp_path, capsys):
    assert cli.main(["build", "test_bracket", "--out", str(tmp_path), "--no-previews"]) == 0
    assert cli.main(["check", "test_bracket", "--out", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    rep = json.loads((tmp_path / "report.json").read_text())
    assert rep["top_z_printed"] == pytest.approx(2.5)
    assert "cog z 0.0 mm" in out and "top z 2.5 mm" in out and "with refs 2.5 mm" in out


def test_imgdiff_ignores_render_noise_and_finds_a_change(tmp_path):
    """The same view on another machine differs by 1 level in a few pixels (CI, 2026-12-03). A changed label does not."""
    import numpy as np
    from PIL import Image

    base = np.full((60, 80, 3), 255, dtype=np.uint8)
    base[20:40, 10:30] = (40, 90, 200)
    noisy, changed = base.copy(), base.copy()
    noisy[21, 11] += 1
    noisy[5, 5] -= 2
    changed[45:50, 50:60] = 0  # a new mark, like another digit
    paths = {}
    for name, img in (("a", base), ("b", noisy), ("c", changed)):
        paths[name] = tmp_path / f"{name}.png"
        Image.fromarray(img).save(paths[name])
    assert cli.main(["imgdiff", str(paths["a"]), str(paths["b"])]) == 0
    assert cli.main(["imgdiff", str(paths["a"]), str(paths["c"])]) == 1
    assert cli.main(["imgdiff", str(paths["a"]), str(paths["a"])]) == 0


def test_diff_finds_a_moved_pocket_with_the_same_volume(tmp_path):
    """A label pocket moved on a part: same volume, same box, same holes. The shape compare must still see it."""
    from build123d import Box, Compound, Pos

    def plate(x):
        p = Box(40, 20, 4) - Pos(x, 0, 1.5) * Box(6, 4, 1)
        p.label = "deck"
        return Compound(children=[p])

    export.write_step(plate(-8), tmp_path / "a.step")
    export.write_step(plate(8), tmp_path / "b.step")
    export.write_step(plate(-8), tmp_path / "c.step")
    d = diff.diff(tmp_path / "a.step", tmp_path / "b.step")
    assert d["volume_delta"] == pytest.approx(0.0, abs=1e-6) and not d["same"]
    assert d["parts_changed"] == ["deck"]
    assert diff.diff(tmp_path / "a.step", tmp_path / "c.step")["same"]


def test_cli_build_writes_the_system_view(tmp_path, monkeypatch):
    """A model with system_view(asm, cfg) gets <model>_system.step and <model>_system_iso.png (owner 2026-12-05:
    the full system on a staged chassis, for human viewing)."""
    from build123d import Box, Compound, Pos, import_step

    mod = models.module("test_bracket")

    def system_view(asm, cfg):
        wheel = Pos(0, 40, 0) * Box(10, 10, 10)
        wheel.label = "ref_wheel_fl"
        return Compound(children=[export.copy_part(p) for p in asm.children or [asm]] + [wheel], label="sys")

    monkeypatch.setattr(mod, "system_view", system_view, raising=False)
    assert cli.main(["build", "test_bracket", "--out", str(tmp_path)]) == 0
    step = tmp_path / "test_bracket_system.step"
    assert step.exists() and (tmp_path / "test_bracket_system_iso.png").stat().st_size > 0
    assert len(import_step(step).solids()) == 2


def test_cli_list_prints_each_model(capsys):
    assert cli.main(["list"]) == 0
    assert capsys.readouterr().out.split() == models.names()
