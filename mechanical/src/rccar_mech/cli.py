"""Command line: build, check and diff one model, list the models. Make targets: mech-build, mech-check, mech-diff,
mech-imgdiff, mech-list.

Exit codes: 0 = no errors (diff: same), 1 = check errors (diff: different), 2 = the command could not run.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

from build123d import Compound

from rccar_mech import checks, components, diff, export, frame_gates, gates, models, params, rangefinder_gates

FACT_FILES = ("print.toml", "hardware.toml")
DENSITY_UNIT = 1e-3  # g/cm3 * mm3 -> g


def _overrides(pairs):
    out = {}
    for p in pairs or []:
        key, _, value = p.partition("=")
        out[key] = value
    return out


def _facts() -> dict[str, dict]:
    return {n: params.load_facts(params.config_path(n)) for n in FACT_FILES if params.config_path(n).exists()}


def printed(asm: Compound) -> Compound:
    parts = [export.copy_part(p) for p in checks.parts(asm) if not models.is_ref(p)]
    return Compound(children=parts, label=f"{asm.label}_printed")


def run_checks(name: str, asm: Compound, cfg: dict, out_dir: Path) -> list[gates.GateResult]:
    """Run the gates of the profile of the model (base gates without a profile)."""
    reg = components.COMPONENTS  # the import registers the components
    prof = gates.load_profile(cfg, reg)
    facts = _facts()
    ctx = gates.Context(name, asm, cfg, facts, reg.resolve(prof.components, facts), out_dir)
    return gates.run(prof, ctx, gates.REGISTRY)


# the imports of the gate modules register their gates in gates.REGISTRY
GATE_MODULES = (frame_gates, rangefinder_gates)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def report(name: str, asm: Compound, cfg: dict, results, out_dir: Path) -> dict:
    facts = _facts()
    found = [f for r in results for f in r.findings]
    density = facts["print.toml"]["material"]["density"]
    pr = printed(asm)
    bb = pr.bounding_box()
    cog = pr.center() if pr.children else None
    rep = {
        "model": name,
        "units": "mm",
        "parameters": cfg,
        "bbox_printed": {"min": [bb.min.X, bb.min.Y, bb.min.Z], "max": [bb.max.X, bb.max.Y, bb.max.Z]},
        "volume_printed_mm3": pr.volume,
        "mass_g": pr.volume * density * DENSITY_UNIT,
        "cog_printed": [cog.X, cog.Y, cog.Z] if cog is not None else None,
        "top_z_printed": bb.max.Z if pr.children else None,
        "top_z_all": asm.bounding_box().max.Z,
        "parts": [{"label": p.label, "ref": models.is_ref(p), "volume_mm3": p.volume} for p in checks.parts(asm)],
        "holes": [h.__dict__ for h in checks.holes(pr)],
        "assumed": [f"{f}: [{t}]" for f, data in facts.items() for t in params.assumed(data)],
        "errors": sum(1 for f in found if f.severity == "error"),
        "warnings": sum(1 for f in found if f.severity == "warning"),
        "gates": [{"id": r.id, "state": r.state, "reason": r.reason, "findings": len(r.findings)} for r in results],
        "not_checked": [r.id for r in results if r.state == "not_checked"],
        "findings": [f.__dict__ for f in found],
        "files": {p.name: _sha(p) for p in sorted(out_dir.glob(f"{name}*")) if p.suffix in (".step", ".stl")},
    }
    (out_dir / "report.json").write_text(json.dumps(rep, indent=2, default=list) + "\n")
    return rep


def cmd_build(a) -> int:
    asm, cfg = models.build(a.model, _overrides(a.set))
    mod = models.module(a.model)
    out_dir = Path(a.out)
    parts = checks.parts(printed(asm))
    export.write_all(asm, out_dir, a.model, mod.STL_TOLERANCE, previews=not a.no_previews, stl_parts=parts)
    system = mod.system_view(asm, cfg) if hasattr(mod, "system_view") else None
    if system is not None:
        export.write_step(system, out_dir / f"{a.model}_system.step")
    if not a.no_previews:
        from rccar_mech import render

        if system is not None:
            title = f"{a.model}: full system (staged chassis)"
            render.iso_png(system, out_dir / f"{a.model}_system_iso.png", title=title)
        for v in getattr(mod, "dimension_views", lambda *_: [])(asm, cfg):
            render.iso_png(v.shape, out_dir / f"{a.model}_{v.name}_iso.png", title=v.title, dims=v.dims, eye=v.eye)
    print(f"mech-build: {a.model} -> {out_dir}")
    return 0


def cmd_check(a) -> int:
    asm, cfg = models.build(a.model, _overrides(a.set))
    out_dir = Path(a.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    results = run_checks(a.model, asm, cfg, out_dir)
    rep = report(a.model, asm, cfg, results, out_dir)
    for r in results:
        print(f"  {r.id:<15} {r.state:<14} {r.reason}".rstrip())
        for f in r.findings:
            print(f"    {f.id:<15} {f.severity:<7} {f.where}: {f.message}")
    heights = ""
    if rep["cog_printed"] is not None:
        heights = (
            f", cog z {rep['cog_printed'][2]:.1f} mm, top z {rep['top_z_printed']:.1f} mm"
            f" (with refs {rep['top_z_all']:.1f} mm)"
        )
    print(
        f"mech-check: {a.model}: {rep['errors']} errors, {rep['warnings']} warnings, mass {rep['mass_g']:.1f} g{heights}"
    )
    for item in rep["assumed"]:
        print(f"  assumed: {item}")
    errored = [r.id for r in results if r.state == "error"]
    if errored:
        print(f"mech-check: gates that could not run: {errored}", file=sys.stderr)
        return 2
    if a.release and rep["not_checked"]:
        print(f"mech-check: release refused, not checked: {rep['not_checked']}", file=sys.stderr)
        return 1
    return 1 if rep["errors"] else 0


def cmd_diff(a) -> int:
    d = diff.diff(Path(a.a), Path(a.b))
    print(json.dumps(d, indent=2))
    return 0 if d["same"] else 1


def cmd_imgdiff(a) -> int:
    d = diff.image_diff(Path(a.a), Path(a.b))
    print(json.dumps(d))
    return 0 if d["same"] else 1


def cmd_list(a) -> int:
    print("\n".join(models.names()))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="rccar_mech")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("build", cmd_build), ("check", cmd_check)):
        p = sub.add_parser(name)
        p.add_argument("model")
        p.add_argument("--out", required=True)
        p.add_argument("--set", action="append", metavar="KEY=VALUE", help="override a design parameter")
        if name == "build":
            p.add_argument("--no-previews", action="store_true")
        else:
            p.add_argument("--release", action="store_true", help="exit 1 when a gate is not_checked")
        p.set_defaults(fn=fn)
    p = sub.add_parser("diff")
    p.add_argument("a")
    p.add_argument("b")
    p.set_defaults(fn=cmd_diff)
    p = sub.add_parser("imgdiff", help="compare two PNG views with a pixel tolerance (exit 1 = different)")
    p.add_argument("a")
    p.add_argument("b")
    p.set_defaults(fn=cmd_imgdiff)
    sub.add_parser("list", help="print the model names (library and design packages)").set_defaults(fn=cmd_list)
    a = ap.parse_args(argv)
    try:
        return a.fn(a)
    except (KeyError, params.ParamError, gates.GateError, models.LayoutError, FileNotFoundError) as e:
        print(f"rccar_mech: {e}", file=sys.stderr)
        return 2
    except (ValueError, TypeError, RuntimeError, OSError, AttributeError) as e:  # a crash is not a check result
        print(f"rccar_mech: {type(e).__name__}: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
