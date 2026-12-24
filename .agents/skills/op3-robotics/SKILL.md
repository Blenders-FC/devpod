---
name: op3-robotics
description: Use for ROBOTIS OP3 model, simulation, package and controller work in BlendersFC. Ground guidance in the checked-out OP3 sources and current ROS/Gazebo versions.
---

# ROBOTIS OP3 project guidance

## Read first
- Follow `AGENTS.md`, then `docs/architecture/simulation-architecture.md`, `docs/architecture/ros2-gazebo-integration.md`, and `docs/project/roadmap.md`.
- Inspect `src/ROBOTIS-OP3-*`, package manifests, Xacro, control configuration, launch files and the `repos.repos` pin. Determine which source is upstream, locally modified, generated or absent from Git before describing it as reproducible.
- Manufacturer simulation documentation is a reference, not evidence that its older instructions match this checkout: https://emanual.robotis.com/docs/en/platform/op3/simulation/ .

## Workflow
1. Verify ROS distribution, Gazebo Sim, OP3 package revisions and controller/plugin versions in the active environment.
2. Trace robot description from Xacro/URDF through spawning and controller startup. Inspect actual joints, limits, transmissions and command/state interfaces; do not infer APIs from another OP3 release.
3. For behavior or locomotion changes, inspect `movement_pkg` implementations and its actual manager/tree interfaces. Coordinate with `humanoid-locomotion` skill.
4. Keep Gazebo simulation interfaces distinct from ROBOTIS hardware interfaces. No hardware access, flashing, motor commands or unrestricted actuator publishing is allowed by this skill.
5. Report what is source-confirmed, runtime-tested, historical or unresolved.

Do not change vendor files or generated assets without establishing ownership and scope. Do not add hardware requirements.
