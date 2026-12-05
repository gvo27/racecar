"""Model registry. A model module has:

- `build(cfg) -> Compound`: the assembly. Printed parts have a plain label. Reference envelopes (not printed:
  boards, battery, chassis posts) have a label that starts with `ref_`.
- `acceptance(asm, cfg) -> list[Finding]`: the model-specific acceptance criteria.
- `STL_TOLERANCE`: the STL chord tolerance (mm).
- Optional: `dimension_views(asm, cfg)` (labeled views) and `system_view(asm, cfg)` (the full system for viewing).

Library models (the pipeline test part) are modules of this package. Their design files are in mechanical/config/.
A design (for example frame_rev3) is a package in mechanical/src/ with `MODELS` (its model module names), its design
files in `<design>/config/<model>.toml`, its tests in `<design>/tests/` and its views in `<design>/views/`. The library
imports no design: this registry finds them.
"""

import importlib
import pkgutil
from pathlib import Path

from rccar_mech import params

REF_PREFIX = "ref_"
SRC = params.REPO_ROOT / "mechanical" / "src"
LIBRARY = "rccar_mech"


class LayoutError(ValueError):
    """The design packages break the layout rules of this module."""


def designs() -> list[str]:
    """The design packages in mechanical/src/."""
    return sorted(m.name for m in pkgutil.iter_modules([str(SRC)]) if m.ispkg and m.name != LIBRARY)


def library_names() -> list[str]:
    return sorted(m.name for m in pkgutil.iter_modules(__path__) if not m.name.startswith("_"))


def _entries() -> list[tuple[str, str]]:
    """(model name, package) of each model."""
    out = [(n, __name__) for n in library_names()]
    for d in designs():
        try:
            out += [(n, d) for n in importlib.import_module(d).MODELS]
        except (ImportError, AttributeError) as e:
            raise LayoutError(f"design package {d}: {type(e).__name__}: {e} (it needs MODELS)") from e
    return out


def _packages() -> dict[str, str]:
    out = {}
    for name, package in _entries():
        if name in out:
            raise LayoutError(f"model {name} is in two packages: {out[name]} and {package}")
        out[name] = package
    return out


def names() -> list[str]:
    return sorted(_packages())


def module(name: str):
    packages = _packages()
    if name not in packages:
        raise KeyError(f"unknown model {name}: {', '.join(sorted(packages))}")
    return importlib.import_module(f"{packages[name]}.{name}")


def config_path(name: str) -> Path:
    """The design file of a model: <design>/config/<name>.toml, or mechanical/config/ for a library model."""
    package = _packages()[name]
    if package == __name__:
        return params.config_path(f"{name}.toml")
    return SRC / package / "config" / f"{name}.toml"


def config(name: str, overrides: dict | None = None) -> dict:
    return params.load_design(config_path(name), overrides)


def build(name: str, overrides: dict | None = None):
    mod = module(name)
    cfg = config(name, overrides)
    return mod.build(cfg), cfg


def acceptance(name: str, asm, cfg) -> list:
    return module(name).acceptance(asm, cfg)


def is_ref(part) -> bool:
    return (part.label or "").startswith(REF_PREFIX)
