"""Folder layout of mechanical/ (owner 2026-12-05): one folder for each design in src/ (models, design files, test
bindings, views). The shared library (src/rccar_mech), the shared facts (config/) and the reusable test suites
(tests/suites) know no design."""

import ast
import pathlib

import pytest

from rccar_mech import models, params

ROOT = pathlib.Path(__file__).resolve().parents[1]
LIBRARY = ROOT / "src" / "rccar_mech"


def test_design_packages_are_found():
    assert "frame_rev3" in models.designs()
    assert "rccar_mech" not in models.designs()


def test_registry_has_the_library_and_the_design_models():
    assert {"test_bracket", "frame_rev3", "lock_coupon", "lock_joint"} <= set(models.names())


def test_one_model_name_in_two_packages_fails(monkeypatch):
    monkeypatch.setattr(models, "_entries", lambda: [("x", "rccar_mech.models"), ("x", "frame_rev3")])
    with pytest.raises(models.LayoutError, match="x"):
        models.names()


@pytest.mark.parametrize("name", ["frame_rev3", "lock_coupon", "lock_joint"])
def test_design_file_is_in_its_design_folder(name):
    assert models.config_path(name) == ROOT / "src" / "frame_rev3" / "config" / f"{name}.toml"
    assert models.module(name).__name__ == f"frame_rev3.{name}"


def test_library_model_design_file_is_in_the_shared_config():
    assert models.config_path("test_bracket") == params.config_path("test_bracket.toml")


def _imports(path: pathlib.Path) -> set[str]:
    out = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            out |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            out.add(node.module.split(".")[0])
    return out


@pytest.mark.parametrize("folder", [LIBRARY, ROOT / "tests" / "suites"], ids=["library", "suites"])
def test_shared_code_imports_no_design(folder):
    designs = set(models.designs())
    bad = {str(p.relative_to(ROOT)): sorted(_imports(p) & designs) for p in folder.rglob("*.py")}
    assert {k: v for k, v in bad.items() if v} == {}


def test_design_models_are_its_design_files():
    """make views builds the models of a design from its config/ folder: each model has one design file, and each
    design file is a model."""
    import importlib

    for d in models.designs():
        files = sorted(p.stem for p in (ROOT / "src" / d / "config").glob("*.toml"))
        assert files == sorted(importlib.import_module(d).MODELS), d


def test_shared_config_holds_facts_and_library_designs_only():
    """A design file of a design package belongs in <design>/config/, not in the shared config/."""
    design_models = set(models.names()) - set(models.library_names())
    misplaced = [p.name for p in params.CONFIG_DIR.glob("*.toml") if p.stem in design_models]
    assert misplaced == []


def test_each_design_has_its_tests_and_views():
    for d in models.designs():
        folder = ROOT / "src" / d
        assert list((folder / "tests").glob("test_*.py")), d
        assert (folder / "views" / "inputs.json").is_file(), d


@pytest.mark.parametrize("init", ["", "raise ImportError('broken')\n"], ids=["no MODELS", "import error"])
def test_broken_design_package_is_a_layout_error(tmp_path, monkeypatch, init):
    """code-review 2026-12-05: a design package without MODELS, or one that fails to import, gives a LayoutError
    with its name, not a bare AttributeError or ImportError."""
    import sys

    (tmp_path / "scratch_design").mkdir()
    (tmp_path / "scratch_design" / "__init__.py").write_text(init)
    monkeypatch.setattr(models, "SRC", tmp_path)
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.delitem(sys.modules, "scratch_design", raising=False)
    with pytest.raises(models.LayoutError, match="scratch_design"):
        models.names()
