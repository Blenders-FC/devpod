---
name: simulation-testing
description: Use to plan and perform scoped ROS 2/Gazebo simulation validation, debugging and regression checks for BlendersFC.
---

# Simulation testing and debugging

## Read first
- Follow `AGENTS.md`, especially test scope and actual-result reporting.
- Consult `docs/development/known-issues.md`, relevant `docs/architecture/` guides, and `docs/project/roadmap.md`.
- Inspect current package tests, launch files, world/SDF, bridge config and container setup before assuming a test entry point.

## Workflow
1. Confirm active DevPod, ROS distribution, Gazebo Sim version, package revisions, overlays, GPU mode and relevant environment variables. Separate host/container results.
2. State a testable question and smallest useful check: static schema/config inspection, package build/test, launch, ROS graph/TF check, simulation behavior or rendering. Do not run tests unless the task asks or repository instructions require them.
3. Check prerequisites and expected observable results from source. For ROS/Gazebo, distinguish process startup from correct data flow and correct simulated behavior.
4. Capture exact command, output/exit status, versions and limits. Classify findings as verified source facts, runtime-verified, historical, assumption or unresolved.
5. Debug one boundary at a time: environment/resources, Gazebo world/model/plugin, ROS node, bridge type/direction/QoS/clock, TF/frame, then visualization/controller. Preserve logs and user changes.

No test may be reported as passed unless it was run and its result inspected. Keep all checks simulation-only; no physical robot commands.
