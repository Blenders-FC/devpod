---
name: agent-handoff
description: Use when starting, pausing, transferring, or
completing development tasks. Maintains shared project
knowledge and enables another AI agent to continue work.
---

# Agent Handoff Protocol

This shared procedure applies to Codex, OpenCode, and future agents. Project files are the source of truth; do not depend on conversation memory. Read `AGENTS.md` and follow its project-specific and safety rules.

## Starting a Task

1. Read AGENTS.md.
2. Read .ai/CURRENT_TASK.md.
3. Read .ai/PROGRESS.md.
4. Read .ai/NEXT_STEPS.md.
5. Read relevant technical documentation.
6. Inspect git status and existing modifications.
7. Identify the actual development environment.

8. Inspect `.ai/tasks/` for an existing record for the requested task and read it before resuming.
9. Check whether `.ai/CURRENT_TASK.md` identifies another active task. If so, save its latest known state to that task's dedicated record before switching. Preserve the record; never overwrite another task's history.
10. Assign a unique task ID if this is a new task. Create `.ai/tasks/<TASK-ID>.md` and update `.ai/CURRENT_TASK.md` to identify it. Do not create a second record when resuming.

Task IDs should be stable and unique (for example, a short category plus sequence or date). Check existing filenames before choosing one. If multiple agents work concurrently, each uses a separate record; coordinate shared summary edits, and do not treat `CURRENT_TASK.md` as a concurrency registry.

Do not assume previous task descriptions are accurate
without inspecting the current implementation.

## During Development

- Whenever significant progress occurs, update the active task record and `.ai/CURRENT_TASK.md`. Significant progress includes important discoveries, architectural decisions, implementation milestones, tests that change understanding, blockers, and scope or priority changes. Do not update for trivial actions.
- Update `.ai/PROGRESS.md` when a milestone matters to overall project progress. Update `.ai/NEXT_STEPS.md` when project priorities or planned work change.
- Record important discoveries, decisions and rationale, unresolved problems, and next steps.
- Preserve user modifications.

Each task record must contain: task ID and title; objective and scope; current status; relevant technical context; work completed; files modified; commands executed and test results; decisions and rationale; known problems and unresolved questions; next steps; and last updated timestamp. Mark unknown historical details as not recorded. Never invent test results or recovered history.

`CURRENT_TASK.md` is only the active-task summary. It must contain task ID, objective, status, latest significant milestone, blockers, immediate next steps, and a link to the full task record. For concurrent tasks, avoid overwriting another agent's summary without coordination; keep each record independently current and explicitly report if a shared-state update is blocked.

## Pausing a Task

Set the task status to `Paused` and update its record and `CURRENT_TASK.md`. Update:

1. .ai/CURRENT_TASK.md
2. The corresponding `.ai/tasks/<TASK-ID>.md`
3. .ai/PROGRESS.md when overall project progress changed
4. .ai/NEXT_STEPS.md when project next steps changed
5. .ai/DECISIONS.md when needed.

Include:

- Objective.
- Implementation status.
- Modified files.
- Commands executed.
- Test results.
- Outstanding problems.
- Exact next actions.

Distinguish verified results from assumptions.

## Completing a Task

- Verify the implementation.
- Run relevant tests.
- Review git diff.
- Update project documentation.
- Set the task record and `CURRENT_TASK.md` status to `Completed` only when the requested work is complete; otherwise record `Paused` or `Blocked` and state why.
- Preserve the completed task record permanently. When another task starts, create or resume its own record and update the active summary.
- Report remaining limitations.

Never claim completion when verification is incomplete.
Never discard uncommitted changes.
Never commit without user authorization.
If any required state file cannot be updated, explicitly report that failure and the affected path.
