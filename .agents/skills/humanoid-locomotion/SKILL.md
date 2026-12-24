---
name: humanoid-locomotion
description: Use for OP3 walking, balance, gait, fall recovery and locomotion evaluation in simulation. Requires inspection of existing project controllers; no hardware control.
---

# Humanoid locomotion

## Read first
- Follow `AGENTS.md`; read `docs/architecture/simulation-architecture.md`, `docs/architecture/ros2-gazebo-integration.md`, `docs/project/roadmap.md`, and `docs/development/known-issues.md`.
- Inspect the OP3 model/control interfaces and current `src/movement_pkg/` code, including `walking_controller.cpp`, walk/kick/get-up actions and behavior-tree wiring. Verify current paths and package versions.

## Workflow
1. Establish the actual simulation timestep, controller update rate, joint limits, masses/inertias, contact model and sensor interfaces from source/config/runtime. Do not assume values from generic OP3 or humanoid papers.
2. Separate commanded gait, low-level joint control, state estimation, balance feedback, contact/fall detection and behavior-tree orchestration. Identify where each exists before proposing a design.
3. Define measurable simulation outcomes (e.g. stable stand, commanded displacement, fall recovery, repeatability) and failure conditions. Record seeds, timestep, controller settings and metrics for comparisons.
4. Inspect joint saturation, timing, contact/foot slip, reset behavior and frame conventions. Treat simulation performance as evidence only for the tested simulated conditions.
5. Use simulation-only validation. Do not deploy commands, tune on physical hardware, or claim sim-to-real transfer without explicit authorization and evidence.

Locomotion capability and balance quality must be described from current implementation and tests, not inferred from action names.
