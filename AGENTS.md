# Project Instructions

## 1. Project Overview

This repository is part of the BlendersFC RoboCup OP3
robot soccer simulation project.

The project uses ROS 2, Gazebo Sim and the ROBOTIS OP3
robot model.

The objective is to maintain and develop a reproducible
robot soccer simulation environment.

The workspace combines upstream ROBOTIS OP3 ROS 2 packages with BlendersFC components for Gazebo pose/ball visualization, field visualization, behavior/movement, and vision. Source files are present under `src/` in some checkouts, but the root `.gitignore` currently excludes `src/`, `scripts/`, and `stuff/`; inspect Git tracking and `repos.repos` before assuming a clean clone contains them. The GPU DevContainer is the primary development target. The no-GPU DevContainer is for compatibility and onboarding; both require separate verification.

## 2. Development Environment

Host operating system:
- Ubuntu 24.04

Development environment:
- DevPod
- Docker
- ROS 2 Jazzy
- Gazebo Sim

Important:
- Development commands must run in the appropriate
  DevPod container.
- Do not assume host and container environments have
  identical package versions.
- Check the active ROS distribution and Gazebo version
  before debugging environment-dependent issues.

## 3. Development Rules

- Inspect existing implementations before modifying them.
- Preserve existing architecture unless changes are justified.
- Avoid unnecessary dependencies.
- Prefer modular and reusable implementations.
- Explain architectural changes.
- Never assume a command succeeded without checking output.

## 4. Testing Requirements

For ROS 2 changes:
- Build affected packages with colcon.
- Check compilation output.
- Run relevant tests.
- Verify ROS 2 topics and interfaces when applicable.

For Gazebo changes:
- Verify SDF validity.
- Verify model loading.
- Check physics behavior.
- Verify ROS-Gazebo communication when applicable.

For SystemVerilog changes:
- Compile the design.
- Run the testbench.
- Report simulation results.

## 5. Git Rules

- Inspect git status before modifying files.
- Never discard existing user changes.
- Do not reset, rebase, or force-push without permission.
- Do not commit automatically.
- Keep changes focused and reviewable.

## 6. Knowledge Management

Before starting a task:
1. Read .ai/CURRENT_TASK.md.
2. Read .ai/PROGRESS.md.
3. Read .ai/NEXT_STEPS.md.
4. Inspect relevant documentation.
5. Inspect git status.

During development:
- All agents, including Codex, OpenCode, and future agents, must maintain the shared task state in project files. Do not rely on conversation or model memory.
- Every task must have a unique ID and a permanent Markdown record in `.ai/tasks/`. Never overwrite or delete an earlier task record.
- When starting a task, check `.ai/CURRENT_TASK.md` and `.ai/tasks/`. Save any active task's latest state to its own record before switching. Resume an existing task by reading its record; do not create a duplicate.
- Update `.ai/CURRENT_TASK.md` to identify the active task. It is a summary, not project history. Concurrent agents must use separate task records and must not assume one current-task summary can represent all work; coordinate edits and report any inability to update shared state.
- On significant progress, update `.ai/CURRENT_TASK.md` and the corresponding task record. Update `.ai/PROGRESS.md` when the milestone affects overall project progress. Significant progress includes technical discoveries, decisions, implementation milestones, test results that change understanding, blockers, and scope or priority changes. Do not update for trivial actions.
- When pausing or completing, explicitly record the status and next steps. Keep verified facts distinct from assumptions and report failures to maintain the state files.
- Follow `.agents/skills/agent-handoff/SKILL.md` for the detailed shared procedure.

Before finishing or pausing:
1. Update CURRENT_TASK.md.
2. Update the task's record under `.ai/tasks/`.
3. Update PROGRESS.md when overall project progress changed.
4. Update NEXT_STEPS.md when project priorities or planned work changed.
5. Record unresolved problems.
6. Report modified files.
7. Report commands and test results as actually observed.

Never claim a test passed unless it was executed
and its result was inspected.

## 7. Documentation

Read [the system overview](docs/architecture/system-overview.md) first. Before changing simulation, ROS-Gazebo integration, or visualization, read the matching guide in `docs/architecture/`. Before changing provisioning or GPU behavior, read the matching guide in `docs/development/`. Check `docs/development/known-issues.md` and [the roadmap](docs/project/roadmap.md) for unresolved questions and scope. Existing detailed guides are indexed from [architecture overview](docs/architecture/overview.md) and [environment guide](docs/development/environment.md). Architectural decisions remain in `.ai/DECISIONS.md`.

The shared handoff procedure is `.agents/skills/agent-handoff/SKILL.md`; it applies to Codex, OpenCode, and future agents. Keep significant discoveries, decisions, milestones, blockers, and test results in the task record and current-task summary. Update `.ai/PROGRESS.md` for project-level milestones. Label repository-backed claims as verified and distinguish historical, assumed, unresolved, and runtime-unverified facts. Cite source paths where practical. Do not turn suggestions in old README text into verified fixes without checking current files or running an appropriate test.

Avoid duplicating information unnecessarily.

## 8. Specialized Agent Skills

Codex and OpenCode can discover project skills under `.agents/skills/`. Read the applicable skill's `SKILL.md` for focused workflows; all skills inherit these rules, the task-state procedure, and the current project documentation. Start with `docs/architecture/system-overview.md`; consult relevant references in `docs/architecture/`, `docs/development/`, and `docs/project/` rather than treating skill text as a substitute for repository facts.

Available skills: `ros2-development`, `gazebo-simulation`, `ros2-gazebo-integration`, `tf2-and-robot-models`, `op3-robotics`, `humanoid-locomotion`, `reinforcement-learning`, `rl-policy-deployment`, and `simulation-testing`. The public-source research and curation decisions are recorded in `docs/project/agent-skill-library.md`.
