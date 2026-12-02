# Agent instructions

This file is for every coding agent. Claude Code reads it through `.claude/CLAUDE.md`. Decision: `docs/adr/0002-agent-instructions.md`.

## Safety: read first
- Read `docs/invariants.md` before any change. To change an invariant, the repo layout, or an interface, write an ADR in `docs/adr/` first (`docs/adr/0000-template.md`) and get the approval of the owner.
- Never start or restart hardware, or a container that touches hardware, without explicit approval of the owner in the current conversation. Never run a fault-injection test. The owner runs the bench checklists. Rules: `.claude/rules/hw-testing.md`.
- The hook `.claude/hooks/hw_guard.py` enforces these rules only in Claude Code. In another agent tool, nothing enforces them: obey them yourself.
- Never claim a hardware result without output from the owner.

## Project
project: autonomous_rc_car_platform
scope: infrastructure + comms layer (actuation, safety, host link, logging); ML model weights stay outside git (models/)
chassis: tamiya_tt02_1:10
goals: [sensor_fusion, object_detection, semantic_slam, racing_trajectory_optimization]
compute: {high_level: raspberry_pi_5 (ros2 jazzy in docker, deploy/car), real_time: esp32-s3-n16r8 (micro-ros client)}
layout: README.md (subproject table); decisions: docs/adr/ (0001 = layout)
roadmap: docs/docker_ros_plan.md
status: docs/{rangefinder,lidar,sim}/README.md, docs/pcb/releases/rev1/review/README.md (rev1), docs/pcb/releases/rev3/review/README.md (mill board)  # each file owns its status; do not copy status here
sim: {repo: gvo27/racecar-sim (pins this repo; moves to simulation/ later), contract: docs/interfaces/sensor_contract.md, findings: docs/sim/README.md}
convention: .claude/ = general rules, skills, agents (no site values); docs/ = facts that change; this file = pointers, no values
cmd: make help  # session: make open (start), make close (end); car host setup: make setup

## Rules, procedures, and reviewers
- Before you change a file, read each `.claude/rules/*.md` file whose `paths:` list matches that file. Also read the `CLAUDE.md` of its subproject (`firmware/`, `mechanical/`, `pcb/`, `ros2_ws/`).
- Procedures are `SKILL.md` files in `.claude/skills/` and `<subproject>/.claude/skills/` (pcb-*, firmware-*, car-deploy, mech-*). Reviewer checklists are in `.claude/agents/`. If your tool does not load them, read them as normal documents.

## Workflow
- Library or framework API: check the upstream docs or source at the pinned version before you write code. Pins: `docs/dependencies.md` (stack pins).
- Non-trivial change (a new feature, many files, the protocol, tuning, or safety): write a plan first. Plan format: `docs/plans/README.md`.
- Write the failing test first. Tests: no system python (host dev tools only through uv). `.claude/`, `docs/`, `deploy/`, `scripts/`: `make checks` (fast, no docker) and `make unit` (ROS image). Other areas: their targets in `make help`.
- Bug or flaky test: find the root cause before a fix. Reproduce it, read the full error, and test one hypothesis with one change at a time. Do not rerun until green. After 3 failed fixes, stop and ask.
- Review: a reviewer that did not make the change runs each verification step. A ROS, micro-ROS, or deploy change gets the `ros2-reviewer` checklist before the code review. Reviewer checklists: `ros2-reviewer`, `pcb-reviewer`, and `mech-reviewer` in `.claude/agents/`, then a code review of the diff.
- Design choice: ask one question at a time. Give 2-3 options with a recommendation.
- Report each check that did not run as "not run".
- Each PR body follows `.github/pull_request_template.md`, with the bench checklist that the owner runs.
- All project text (docs, `.claude/*`, PR, commit, and review text, user-facing strings) is ASD-STE100: `.claude/rules/writing.md`.
