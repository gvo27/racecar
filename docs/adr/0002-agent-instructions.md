# 0002: Agent instructions that work without a personal harness

- Status: Proposed
- Date: 2026-12-02
- Plan: `docs/plans/README.md` (format). Research and plan: gvo27/claude PR #35, `docs/plans/2026-12-01-scope-boundary/README.md`.

## Context
- Before this change, the agent instructions of this repo used Claude Code formats only: `.claude/CLAUDE.md`, `.claude/rules/`, `.claude/skills/`, `.claude/agents/`, and the hook `.claude/hooks/hw_guard.py`. The repo had no `AGENTS.md`, the shared instruction file of other agent tools (https://agents.md/).
- Some project guides required files of one user's personal Claude Code setup (`~/.claude`): `.claude/CLAUDE.md` gave non-trivial work to the user skill `engineering-workflow`, and `hw-research` told the agent to read `~/.claude/skills/upstream-research/SKILL.md` first. A collaborator, a different agent tool, or a cloud session does not have those files.
- Claude Code reads `AGENTS.md` directly only when no `CLAUDE.md` applies. A repo with both files imports `AGENTS.md` from `CLAUDE.md` (https://code.claude.com/docs/en/memory, read 2026-11-30).

## Decision
The repo holds every rule, check, gate, and file format that its work needs. A personal harness or a shared plugin can help, but no project guide requires it.

- Root `AGENTS.md` holds the shared instructions: safety first, the project facts, how to find the path rules and procedures, and the minimum workflow. `.claude/CLAUDE.md` imports it with `@../AGENTS.md` and adds only what Claude Code needs.
- `docs/plans/README.md` owns the plan format, including owner features: steps that only the owner can do (a print, a fit test, a SolidWorks review).
- A project guide names a user-scope tool only as an option.

## Consequences
- Another agent tool gets the same rules from `AGENTS.md`. The hardware rules (invariant 6) stay text for those tools: `hw_guard` is a Claude Code hook, and only Claude Code runs it. `AGENTS.md` says this. A separate decision can add a confirmation to the `make` targets.
- The context check of the user skill `project-context` reports a project guide that points into `~/.claude` or names a user skill or agent (`make context`, optional: it prints WARN when the script is missing).
- `deploy/tests/test_claude_agents.py` checks the paths in `AGENTS.md` and that no project guide requires a user-scope path.
- The owner must accept this ADR before the PR that adds it leaves draft.
