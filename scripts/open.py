"""Start a session. Template: skill setup-shop (templates/scripts/open.py).

Usage: uv run --no-project python scripts/open.py [--no-plugins] [REPO ...]
REPO defaults to ".". The first REPO is the project: open also sets up its environment.
The other REPOs get the git step only.

Steps, safe to run again:
  1. git: fetch, then fast-forward the current branch. Stop if the branch diverged.
  2. env: uv sync (pyproject.toml), direnv allow (.envrc).
  3. plugins: install each plugin that settings.json enables and that is not installed.
     Skip the plugins of the builtin marketplace (<name>@builtin). Claude Code manages them.
  4. Suggest: each plugin that settings.json sets to false, with the command that turns it on
     for this session (local scope). The project value overrides the user value.
     make close turns the plugin off again.
     Each manual skill of the project (.claude/skills/, disable-model-invocation: true).
     This step only reads files. --no-plugins does not skip it.
  5. smoke: if the Makefile has a smoke target, run make smoke. A failure is a FAIL:
     fix the old state before new work.
  6. plans: one INFO line for each active plan in docs/plans/ (a file, or a folder with
     the status in README.md). For a plan folder, the line names the active feature of
     features.json and the first "Next step:" line of progress.md. Reads files only.
  7. Print a checklist. Write the stamp <git dir>/make-open.stamp if no step failed.
Each line is: STATUS message. Exit 1 if a step failed. Standard library only.
The script never resets, rebases, stashes, or pushes.
"""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

FETCH_TIMEOUT = 60  # seconds; a stalled network must not block the session
SYNC_TIMEOUT = 600  # uv sync can download many packages
TOOL_TIMEOUT = 300  # direnv, claude plugin list and install
BUILTIN = "@builtin"  # plugin id suffix of the marketplace that Claude Code manages
# Paths whose change needs a reload in Claude Code, and the command for it.
RELOADS = [
    (
        (
            "skills/",
            ".claude/skills/",
            "commands/",
            ".claude/commands/",
            "agents/",
            ".claude/agents/",
        ),
        "/reload-skills",
    ),
    (("settings.json", ".claude/settings.json", ".claude-plugin/", "hooks/"), "/reload-plugins"),
]
# Variables that point git at another repo. git -C must use the repo that we give it.
ENV = {
    k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")
}
ENV["GIT_TERMINAL_PROMPT"] = "0"
STAMP = "make-open.stamp"
LOCAL_SETTINGS = ".claude/settings.local.json"  # local scope: make close drops its enables
SKILL_DESC = 120  # characters of a skill description in a suggestion line
SMOKE_TIMEOUT = 300  # a smoke check takes seconds; this only stops a hang
SMOKE_TARGET = re.compile(r"^smoke\s*:(?!=)", re.MULTILINE)  # a target, not smoke := x
ACTIVE = re.compile(r"^\W*status\W*:?\W*active\b", re.IGNORECASE | re.MULTILINE)
NEXT_STEP = re.compile(r"^\W*next step\W*:\s*(.+?)\s*$", re.IGNORECASE | re.MULTILINE)


def run(cmd, cwd=None, timeout=None):
    try:
        return subprocess.run(
            cmd, cwd=cwd, capture_output=True, text=True, check=False, env=ENV, timeout=timeout
        )
    except subprocess.TimeoutExpired:
        return subprocess.CompletedProcess(cmd, 124, "", f"timeout after {timeout}s")
    except FileNotFoundError:
        return subprocess.CompletedProcess(cmd, 127, "", f"{cmd[0]}: command not found")


def git(repo, *args, timeout=None):
    return run(["git", "-C", str(repo), *args], timeout=timeout)


def out(repo, *args):
    return git(repo, *args).stdout.strip()


def first_line(text):
    return (text.strip().splitlines() or ["unknown error"])[0]


def sync_git(repo, name, lines, reloads, stale):
    """Fetch and fast-forward. Return False if a step failed."""
    if git(repo, "rev-parse", "--git-dir").returncode != 0:
        lines.append(f"FAIL {name}: not a git repo")
        return False
    r = git(repo, "fetch", "--quiet", "--prune", "--all", timeout=FETCH_TIMEOUT)
    if r.returncode != 0:
        lines.append(
            f"WARN {name}: fetch failed, the remote state can be old: {first_line(r.stderr)}"
        )
        stale.add(name)
    branch = out(repo, "branch", "--show-current")
    if not branch:
        lines.append(f"WARN {name}: HEAD is detached: not pulled")
        return True
    if git(repo, "rev-parse", "--verify", "--quiet", f"{branch}@{{u}}").returncode != 0:
        why = "upstream gone" if out(repo, "config", f"branch.{branch}.merge") else "no upstream"
        lines.append(f"WARN {name}: branch {branch}: {why}: not pulled")
        return True
    r = git(repo, "rev-list", "--left-right", "--count", "HEAD...@{u}")
    if r.returncode != 0:
        lines.append(f"FAIL {name}: cannot compare {branch} with upstream: {first_line(r.stderr)}")
        return False
    ahead, behind = (int(n) for n in r.stdout.split())
    if behind == 0:
        note = f", {ahead} commit(s) not pushed" if ahead else ""
        lines.append(f"OK   {name}: {branch} up to date{note}")
        return True
    if ahead:
        lines.append(
            f"WARN {name}: {branch} diverged ({ahead} ahead, {behind} behind): not pulled."
            " Rebase or merge by hand"
        )
        return True
    return fast_forward(repo, name, branch, behind, lines, reloads)


def fast_forward(repo, name, branch, behind, lines, reloads):
    """Fast-forward to upstream and add the reloads that the changed paths need.
    Return False if the merge failed."""
    old = out(repo, "rev-parse", "HEAD")
    r = git(repo, "merge", "--ff-only", "--quiet", "@{u}")
    if r.returncode != 0:
        lines.append(f"FAIL {name}: {branch} fast-forward failed: {first_line(r.stderr)}")
        return False
    lines.append(f"OK   {name}: pulled {branch} +{behind} commit(s)")
    changed = [
        p for p in git(repo, "diff", "-z", "--name-only", old, "HEAD").stdout.split("\0") if p
    ]
    for prefixes, command in RELOADS:
        if any(p.startswith(prefixes) for p in changed):
            reloads.add(command)
    return True


def setup_env(repo, lines):
    """uv sync and direnv allow. Return False if a step failed."""
    ok = True
    if (repo / "pyproject.toml").is_file():
        cmd = ["uv", "sync", "--frozen"] if (repo / "uv.lock").is_file() else ["uv", "sync"]
        r = run(cmd, cwd=repo, timeout=SYNC_TIMEOUT)
        if r.returncode == 0:
            lines.append(f"OK   env: {' '.join(cmd)}")
        else:
            lines.append(f"FAIL env: {' '.join(cmd)}: {first_line(r.stderr)}")
            ok = False
    if (repo / ".envrc").is_file():
        if not shutil.which("direnv"):
            lines.append(
                "FAIL env: .envrc needs direnv. Install it on the host, then run make open"
            )
            ok = False
        elif run(["direnv", "allow", "."], cwd=repo, timeout=TOOL_TIMEOUT).returncode == 0:
            lines.append("OK   env: direnv allow")
        else:
            lines.append("FAIL env: direnv allow failed: run it by hand in the repo")
            ok = False
    return ok


def plugin_map(path):
    """The enabledPlugins map of a settings file, without builtin plugins. {} if unreadable."""
    try:
        plugins = json.loads(path.read_text()).get("enabledPlugins") or {}
    except (OSError, ValueError, AttributeError):
        return {}
    if not isinstance(plugins, dict):
        return {}
    return {k: v for k, v in plugins.items() if not k.endswith(BUILTIN)}


def enabled(path):
    """The plugin ids that a settings file enables. Builtin plugins are not included."""
    return sorted(k for k, v in plugin_map(path).items() if v)


def config_dir():
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def suggest_plugins(repo, lines):
    """Name each plugin that is off by default and the command that turns it on.
    The project value of a plugin overrides its user value."""
    merged = {
        **plugin_map(config_dir() / "settings.json"),
        **plugin_map(repo / ".claude/settings.json"),
    }
    off = sorted(k for k, v in merged.items() if v is False)
    local = plugin_map(repo / LOCAL_SETTINGS)
    for plugin in off:
        if local.get(plugin) is True:
            lines.append(
                f"INFO plugins: on for this session: {plugin} (local scope). make close turns it off"
            )
        else:
            lines.append(
                f"INFO plugins: off by default: {plugin}. On for this session:"
                f" claude plugin install {plugin} --scope local"
            )
    if any(local.get(p) is not True for p in off):
        lines.append("INFO plugins: after an install, type /reload-plugins in Claude Code")


def frontmatter(path):
    """The top-level keys of a SKILL.md frontmatter. Folded values join to one line."""
    try:
        text = path.read_text(errors="replace")
    except OSError:
        return {}
    head = text.split("\n---", 1)[0].splitlines() if text.startswith("---") else []
    keys, key = {}, None
    for line in head[1:]:
        if line[:1] in (" ", "\t") and key:
            keys[key] = f"{keys[key]} {line.strip()}".strip()
        elif ":" in line:
            key, _, value = line.partition(":")
            key, value = key.strip(), value.strip()
            keys[key] = "" if value in (">", "|", ">-", "|-") else value.strip("\"'")
    return keys


def suggest_skills(repo, lines):
    """Name each manual skill of the project. Claude does not load it on its own."""
    for path in sorted((repo / ".claude/skills").glob("*/SKILL.md")):
        keys = frontmatter(path)
        if keys.get("disable-model-invocation", "").lower() != "true":
            continue
        name = keys.get("name") or path.parent.name
        desc = keys.get("description", "")
        desc = desc if len(desc) <= SKILL_DESC else desc[: SKILL_DESC - 3] + "..."
        lines.append(f"INFO skills: manual skill /{name}" + (f": {desc}" if desc else ""))


def install_plugins(repo, lines, reloads):
    """Install the enabled plugins that are missing. Return False if an install failed."""
    wanted = [(p, "user") for p in enabled(config_dir() / "settings.json")]
    wanted += [(p, "project") for p in enabled(repo / ".claude/settings.json")]
    if not wanted:
        return True
    if not shutil.which("claude"):
        lines.append("WARN plugins: claude not found: cannot check the enabled plugins")
        return True
    r = run(["claude", "plugin", "list", "--json"], cwd=repo, timeout=TOOL_TIMEOUT)
    try:
        installed = json.loads(r.stdout)
        if not isinstance(installed, list) or not all(isinstance(p, dict) for p in installed):
            raise ValueError("not a list of objects")
    except ValueError:
        lines.append(f"WARN plugins: cannot read claude plugin list --json: {first_line(r.stderr)}")
        return True
    here = str(repo.resolve())
    have = {
        (p.get("id"), p.get("scope"))
        for p in installed
        if p.get("scope") == "user" or p.get("projectPath") == here
    }
    ok, missing = True, [(p, s) for p, s in wanted if (p, s) not in have]
    for plugin, scope in missing:
        cmd = ["claude", "plugin", "install", plugin, "--scope", scope]
        r = run(cmd, cwd=repo, timeout=TOOL_TIMEOUT)
        if r.returncode == 0:
            lines.append(f"OK   plugins: installed {plugin} ({scope})")
            reloads.add("/reload-plugins")
        else:
            lines.append(f"FAIL plugins: {' '.join(cmd)}: {first_line(r.stderr or r.stdout)}")
            ok = False
    if not missing:
        lines.append(f"OK   plugins: {len(wanted)} enabled plugin(s) installed")
    return ok


def run_smoke(repo, lines):
    """Run make smoke if the Makefile has the target. Return False if it failed."""
    makefile = repo / "Makefile"
    if not makefile.is_file() or not SMOKE_TARGET.search(makefile.read_text()):
        return True
    r = run(["make", "-s", "smoke"], cwd=repo, timeout=SMOKE_TIMEOUT)
    if r.returncode == 0:
        lines.append("OK   smoke: make smoke passed")
        return True
    detail = ((r.stderr or r.stdout).strip().splitlines() or ["no output"])[-1]
    lines.append(f"FAIL smoke: make smoke failed ({detail}). Fix the old state before new work")
    return False


def head(path, n=10):
    try:
        return "\n".join(path.read_text(errors="replace").splitlines()[:n])
    except OSError:
        return ""


def active_feature(folder):
    """Return 'feature <id> (<status>)' for the first feature that is not passing, or ''."""
    try:
        features = json.loads((folder / "features.json").read_text()).get("features", [])
    except (OSError, ValueError, AttributeError):
        return ""
    todo = [f for f in features if isinstance(f, dict) and f.get("status") != "passing"]
    # in_progress first, else the first in list order (the priority)
    f = min(todo, key=lambda f: f.get("status") != "in_progress", default=None)
    return f"feature {f.get('id')} ({f.get('status')})" if f else ""


def show_plans(repo, lines):
    """Write one INFO line for each active plan: the feedforward for the session."""
    plans = repo / "docs/plans"
    found = [(f, f) for f in plans.glob("*.md")] + [
        (f.parent, f) for f in plans.glob("*/README.md")
    ]
    for folder, status_file in sorted(found):
        if not ACTIVE.search(head(status_file)):
            continue
        if folder == status_file:  # a plan file: no handoff files
            lines.append(f"INFO plan: {folder.relative_to(repo)}")
            continue
        parts = [active_feature(folder)]
        if m := NEXT_STEP.search(head(folder / "progress.md", 40)):
            parts.append(f"Next step: {m.group(1)}")
        detail = ". ".join(p for p in parts if p)
        lines.append(f"INFO plan: {folder.relative_to(repo)}/" + (f": {detail}" if detail else ""))


def stamp_path(repo):
    path = Path(out(repo, "rev-parse", "--git-path", STAMP))
    return path if path.is_absolute() else repo / path


def write_stamp(repo):
    stamp_path(repo).write_text("")


def main(argv):
    plugins = "--no-plugins" not in argv
    repos = [Path(a).expanduser() for a in argv if a != "--no-plugins"] or [Path(".")]
    lines, reloads, stale, ok = [], set(), set(), True
    for i, repo in enumerate(repos):
        name = "." if i == 0 else str(repo)
        ok &= sync_git(repo, name, lines, reloads, stale)
    project = repos[0]
    ok &= setup_env(project, lines)
    ok &= run_smoke(project, lines)
    if plugins:
        ok &= install_plugins(project, lines, reloads)
    suggest_plugins(project, lines)
    suggest_skills(project, lines)
    show_plans(project, lines)
    lines += [f"TODO type {c} in Claude Code" for c in sorted(reloads)]
    if ok and "." not in stale:  # no stamp after a failed fetch: the hook keeps reminding
        write_stamp(project)
        lines.append("OK   open: ready. Fix each WARN line before you depend on it")
    else:
        lines.append("FAIL open: fix each FAIL line, then run make open again")
    print("\n".join(lines))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
