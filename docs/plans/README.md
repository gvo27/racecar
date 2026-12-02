# Plans

This file owns the plan format of this repo. Agents and tools read this file first. Change it only with the approval of the owner.

## Plan files
- A plan for one session is one file: `docs/plans/<date>-<topic>.md`. Its first lines have `Status: active`.
- A plan for more than one session is a folder: `docs/plans/<date>-<topic>/`, with three files:
  - `README.md`: the `Status:` line, the goal, the scope, and the steps.
  - `features.json`: the scope as a list of features. The order of the list is the priority.
  - `progress.md`: the current state and the session log.
- When the work ends or the owner cancels it, change the status to `done` or `cancelled`. Then move the plan to `docs/archive/plans/` with `git mv`.

## features.json
```json
{"plan": "<topic>", "features": [{"id": "a-name", "title": "...", "behavior": "what a user sees",
  "verification": ["each step that proves it"], "status": "not_started",
  "evidence": ["command: result, or commit"], "notes": ""}]}
```
- Status: `not_started`, `in_progress`, `blocked`, or `passing`. Only one feature is `in_progress`.
- The agent changes only `status`, `evidence`, and `notes`. To add, change, or remove a feature, get the approval of the owner. Then write a line in `progress.md`.
- A feature is `passing` only when each verification step ran. Its evidence is a command and its result, a commit, or a link to a stored review (a PR comment or a file).
- Before a feature is `passing`, a reviewer that did not make the change runs each verification step and accepts the result.

## Owner features
An owner feature is a step that only the owner can do, for example a print, a fit test, or a review in a GUI tool. Keep it separate from the agent feature that it checks. An agent feature cannot claim a physical result.
- Its verification names the owner action, the pass condition, and the record location (a findings log or a PR comment).
- It stays `blocked` until the owner gives a dated result. The agent can record the explicit words of the owner, with the date and the source. The agent never infers a physical result.
- The reviewer checks the record against the pass condition. With no record, or with an unclear source, the feature stays `blocked`.
- A failed result also stays `blocked`. Record the failure. Get the approval of the owner before you add a feature that fixes it.
- Work that needs the owner feature waits. Other work can continue.
- When a change makes evidence old, set the affected feature to `in_progress` (agent feature) or `blocked` (owner feature), and verify it again.

## progress.md
- The section "Current state" comes first: what is verified now, the active feature, the blocker, and the next step. Update it at the end of each session.
- Then the session log, with the newest entry first. Each entry has the date, the goal, the work done, the verification that ran, the commits, the risk, and the next step.
- Keep the file to about 100 lines. Delete the oldest entries only after they are committed: then git keeps them.
