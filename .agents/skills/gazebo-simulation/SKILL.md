---
name: gazebo-simulation
description: Use for modern Gazebo Sim worlds, SDF, models, systems, plugins, launch and physics in BlendersFC. Excludes Gazebo Classic assumptions.
---

# Modern Gazebo Sim

## Read first
- Follow `AGENTS.md` and task-state rules.
- Consult `docs/architecture/simulation-architecture.md`, `docs/architecture/ros2-gazebo-integration.md`, `docs/development/environment-setup.md`, and `docs/development/known-issues.md` as relevant.
- Inspect the actual world, SDF, model and launch sources before proposing changes. Check `repos.repos` and Git tracking for external or ignored assets.

## Workflow
1. Confirm the intended DevPod/container, `ROS_DISTRO`, `gz sim --version`, installed Gazebo/SDFormat package versions and plugin availability. Gazebo Sim 8 / Harmonic is the project target, not proof of the active environment.
2. Use modern Gazebo commands/APIs (`gz`, Gazebo Sim, SDFormat and where relevant `ros_gz`). Do not use Gazebo Classic (`gazebo`, `gazebo_ros_pkgs`, Classic plugin APIs) guidance unless source proves a specific legacy dependency.
3. Trace world loading, model insertion, systems/plugins, resources and physics from actual files. Check plugin ABI and SDF schema against installed versions instead of copying examples blindly.
4. For changes, follow `AGENTS.md`: inspect existing implementation, validate SDF/model loading and relevant runtime behavior when requested, and report what was actually checked.

Do not install plugins or alter container configuration unless requested. Do not control physical robots. Treat rendering/GPU behavior as environment-specific; see `docs/development/gpu-and-no-gpu.md`.
