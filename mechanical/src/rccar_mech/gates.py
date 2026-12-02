"""Gates: registered checks, component roles and profiles. Check ids: docs/mechanical/conventions.md

The structure follows the gate registry and the result states of CADCLAW v0.11.0
(https://github.com/sunnyday-technologies/CADCLAW, MIT). No code is copied.

- A gate is one registered check. It has an id, the roles that it needs and a function `fn(ctx) -> list[Finding]`.
- A component is an object with the facts of one part (a fastener, a sensor, a chassis). A role (for example
  `fastener.deck_lock`) has a kind (the text before the dot). The contract of the kind is a list of attributes.
- A profile (table `[profile]` of the design file) selects the gates and the component of each role. A model
  without a profile runs the base gates.

States: pass, fail (an error finding), error (the gate could not run: unknown gate, missing role, crash),
not_applicable, not_checked (a value is not measured). A release refuses not_checked.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from rccar_mech import checks, models

STATES = ("pass", "fail", "error", "not_applicable", "not_checked")
# a gate that raises one of these could not run (bad geometry, bad config): state error
GATE_CRASH = (ArithmeticError, AttributeError, IndexError, KeyError, OSError, RuntimeError, TypeError, ValueError)


class GateError(ValueError):
    """A profile, a registry or a component breaks the rules of this module."""


class NotChecked(Exception):
    """A gate cannot decide because a value is not measured."""


class NotApplicable(Exception):
    """The gate does not apply to this model."""


def need(value, what: str):
    """The value, or NotChecked when it is None (not measured)."""
    if value is None:
        raise NotChecked(f"{what}: not measured")
    return value


@dataclass(frozen=True)
class Gate:
    id: str
    roles: tuple[str, ...]
    fn: Callable
    summary: str


@dataclass(frozen=True)
class GateResult:
    id: str
    state: str
    findings: list = field(default_factory=list)
    reason: str = ""


class Registry:
    def __init__(self):
        self._gates: dict[str, Gate] = {}

    def add(self, gate: Gate) -> Gate:
        if gate.id in self._gates:
            raise GateError(f"gate {gate.id} is registered twice")
        self._gates[gate.id] = gate
        return gate

    def gate(self, gate_id: str, roles: tuple[str, ...] = (), summary: str = ""):
        def deco(fn):
            self.add(Gate(gate_id, tuple(roles), fn, summary))
            return fn

        return deco

    def get(self, gate_id: str) -> Gate:
        return self._gates[gate_id]

    def remove(self, gate_id: str) -> None:
        del self._gates[gate_id]

    def __contains__(self, gate_id: str) -> bool:
        return gate_id in self._gates


class Components:
    """Component factories by kind and name. A factory takes the facts (file name -> data) and returns an object."""

    def __init__(self):
        self._contracts: dict[str, tuple[str, ...]] = {}
        self._factories: dict[tuple[str, str], Callable] = {}

    def contract(self, kind: str, attrs: tuple[str, ...]) -> None:
        self._contracts[kind] = tuple(attrs)

    def has_kind(self, kind: str) -> bool:
        return kind in self._contracts

    def add(self, kind: str, name: str, factory: Callable) -> None:
        if kind not in self._contracts:
            raise GateError(f"no contract for the kind {kind}")
        if (kind, name) in self._factories:
            raise GateError(f"component {kind}/{name} is registered twice")
        self._factories[(kind, name)] = factory

    def resolve(self, selection: dict[str, str], facts: dict) -> dict[str, object]:
        """Role -> component object. Each object must have the attributes of the contract of its kind."""
        out = {}
        for role, name in selection.items():
            kind = role.split(".", 1)[0]
            if (kind, name) not in self._factories:
                raise GateError(f"role {role}: unknown component {name} of kind {kind}")
            obj = self._factories[(kind, name)](facts)
            missing = [a for a in self._contracts[kind] if not hasattr(obj, a)]
            if missing:
                raise GateError(f"role {role}: component {name} breaks the {kind} contract, missing {missing}")
            out[role] = obj
        return out


@dataclass(frozen=True)
class Profile:
    gates: tuple[str, ...]
    components: dict[str, str]


@dataclass
class Context:
    name: str
    asm: object
    cfg: dict
    facts: dict
    components: dict
    out_dir: Path

    def component(self, role: str):
        return self.components[role]


REGISTRY = Registry()
COMPONENTS = Components()
BASE_GATES = (
    "MECH-LABEL",
    "MECH-VALID",
    "MECH-WALL",
    "MECH-BED",
    "MECH-INTERFERE",
    "MECH-ACCEPT",
    "MECH-EXPORT",
    "MECH-STEP",
    "MECH-MESH",
)


def load_profile(cfg: dict, components: Components) -> Profile:
    """The profile of a design file. No [profile] table: the base gates and no components."""
    prof = cfg.get("profile")
    if prof is None:
        return Profile(BASE_GATES, {})
    ids = tuple(prof.get("gates", ()))
    if not ids:
        raise GateError("profile selects no gate")
    twice = sorted({g for g in ids if ids.count(g) > 1})
    if twice:
        raise GateError(f"profile selects a gate twice: {twice}")
    sel = dict(prof.get("components", {}))
    unknown = sorted(r for r in sel if not components.has_kind(r.split(".", 1)[0]))
    if unknown:
        raise GateError(f"profile has roles of an unknown kind: {unknown}")
    return Profile(ids, sel)


def run_one(gate_id: str, ctx: Context, registry: Registry) -> GateResult:
    if gate_id not in registry:
        return GateResult(gate_id, "error", reason="unknown gate")
    gate = registry.get(gate_id)
    missing = [r for r in gate.roles if r not in ctx.components]
    if missing:
        return GateResult(gate_id, "error", reason=f"profile has no component for the roles {missing}")
    try:
        found = list(gate.fn(ctx) or [])
    except NotChecked as e:
        return GateResult(gate_id, "not_checked", reason=str(e))
    except NotApplicable as e:
        return GateResult(gate_id, "not_applicable", reason=str(e))
    except GATE_CRASH as e:  # a crash is the state error, never pass
        return GateResult(gate_id, "error", reason=f"{type(e).__name__}: {e}")
    state = "fail" if any(f.severity == "error" for f in found) else "pass"
    return GateResult(gate_id, state, found)


def run(profile: Profile, ctx: Context, registry: Registry = REGISTRY) -> list[GateResult]:
    return [run_one(g, ctx, registry) for g in profile.gates]


# ---- base gates: the generic checks of checks.py --------------------------------------------------------------


def _printed(ctx: Context):
    return [p for p in checks.parts(ctx.asm) if not models.is_ref(p)]


def _stls(ctx: Context) -> list[Path]:
    return [ctx.out_dir / f"{ctx.name}_{p.label}.stl" for p in _printed(ctx)]


@REGISTRY.gate("MECH-LABEL", summary="each leaf part has a unique label")
def _labels(ctx):
    return checks.labels(ctx.asm)


@REGISTRY.gate("MECH-VALID", summary="each part is a valid solid with a volume")
def _valid(ctx):
    return [f for p in checks.parts(ctx.asm) for f in checks.validity(p)]


@REGISTRY.gate("MECH-WALL", summary="wall from each hole >= min_wall")
def _walls(ctx):
    return [f for p in _printed(ctx) for f in checks.walls(p, ctx.facts["print.toml"])]


@REGISTRY.gate("MECH-BED", summary="each printed part fits the print bed")
def _bed(ctx):
    return [f for p in _printed(ctx) for f in checks.bed_fit(p, ctx.facts["print.toml"])]


@REGISTRY.gate("MECH-INTERFERE", summary="no two parts overlap")
def _interfere(ctx):
    return checks.interference(checks.parts(ctx.asm))


@REGISTRY.gate("MECH-ACCEPT", summary="the acceptance criteria of the model")
def _accept(ctx):
    return models.acceptance(ctx.name, ctx.asm, ctx.cfg)


@REGISTRY.gate("MECH-EXPORT", summary="the STEP and STL files exist")
def _export(ctx):
    out = []
    if not _printed(ctx):
        out.append(checks.Finding("MECH-EXPORT", "warning", ctx.name, "no printed part (all parts are ref_)"))
    for path in [ctx.out_dir / f"{ctx.name}.step", *_stls(ctx)]:
        if not path.exists():
            out.append(checks.Finding("MECH-EXPORT", "error", path.name, "missing: run make mech-build"))
    return out


@REGISTRY.gate("MECH-STEP", summary="the STEP file reads back with the model volume, box and labels")
def _step(ctx):
    step = ctx.out_dir / f"{ctx.name}.step"
    if not step.exists():
        raise NotChecked(f"{step.name} is missing (MECH-EXPORT)")
    return checks.step_round_trip(ctx.asm, step)


@REGISTRY.gate("MECH-MESH", summary="each STL is watertight with a consistent winding")
def _mesh(ctx):
    paths = [p for p in _stls(ctx) if p.exists()]
    if not paths:
        raise NotChecked("no STL file (MECH-EXPORT)")
    return [f for p in paths for f in checks.mesh(p)]
