---
name: ros2-development
description: Use for ROS 2 package, node, launch, interface, QoS, lifecycle, and colcon work in BlendersFC. Verify the actual Jazzy environment and repository sources before advising.
---

# ROS 2 development in BlendersFC

## Read first
- Follow root `AGENTS.md`, including task-state and testing rules.
- Use `docs/architecture/system-overview.md` for the component map, `docs/development/environment-setup.md` for provisioning, and `docs/development/known-issues.md` for known limitations.
- Inspect the target package's `package.xml`, build files, launch/config files and source. Relevant current custom packages include `gazebo_pose_tf`, `soccer_field_viz`, `movement_pkg`, and `vision_pkg`; verify Git tracking and `repos.repos` before assuming they exist in a clean checkout.

## Workflow
1. Establish whether commands are being run in the intended DevPod container. Check `ROS_DISTRO`, `ros2 --version`, installed package versions and environment overlays; do not infer container state from the host.
2. Inspect current package manifests and actual APIs before proposing dependencies, message types, launch syntax or commands. The target is ROS 2 Jazzy, but confirm the running environment.
3. Preserve package language/build conventions. Follow existing node, parameter, QoS, namespace and launch patterns unless a change is justified.
4. For ROS/Gazebo behavior, use the `ros2-gazebo-integration` skill and current project bridge configuration. Never infer topic names from old notes.
5. Build and run requested checks according to `AGENTS.md`; report exact commands and observed outcomes. Do not claim runtime or test verification that did not occur.

Do not install dependencies without authorization. Do not send commands to physical robots or publish unrestricted actuator commands. Simulation interaction must remain within the user's explicit task scope.
