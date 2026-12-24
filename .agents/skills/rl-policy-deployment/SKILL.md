---
name: rl-policy-deployment
description: Use for designing a simulation-only interface between a trained RL policy and ROS 2 in BlendersFC. Verify an actual policy/trainer and interfaces before proposing deployment changes.
---

# RL policy deployment

## Read first
- Follow `AGENTS.md`; read `docs/architecture/ros2-gazebo-integration.md`, `docs/architecture/simulation-architecture.md`, `docs/project/roadmap.md`, and `docs/development/known-issues.md`.
- Inspect whether a policy artifact, trainer, inference runtime, ROS node, environment wrapper and command interface actually exist. Check package versions and repository tracking; do not assume an RL stack.

## Workflow
1. Write down a versioned contract: observation ordering/units, normalization, action meaning/range, control rate, frame/time assumptions, terminal/reset behavior and model/runtime versions.
2. Keep inference separate from ROS transport and robot control. Inspect existing package conventions and dependencies before choosing an adapter. Do not introduce a runtime/framework without explicit scope and approval.
3. Validate artifact provenance and compatibility, deterministic preprocessing, finite outputs, stale observations, latency and safe saturation in simulation. Log raw/normalized inputs and bounded outputs for diagnosis.
4. Test against a baseline and failure cases in simulation; a loaded model or successful inference call does not prove task performance.
5. Record exact tests and limits. Physical deployment requires a separate explicit task, hardware safety review and authorization.

Never load or execute a policy against a physical robot, publish unrestricted actuator commands, or download model artifacts as part of this guidance.
