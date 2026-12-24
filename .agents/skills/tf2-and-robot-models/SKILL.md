---
name: tf2-and-robot-models
description: Use for TF2 frame trees, URDF/Xacro, SDF model frames and robot/pose visualization in the BlendersFC ROS 2 Jazzy and Gazebo Sim project.
---

# TF2, URDF and SDF

## Read first
- Follow `AGENTS.md`; read `docs/architecture/ros2-gazebo-integration.md`, `docs/architecture/visualization.md`, and `docs/architecture/simulation-architecture.md`.
- Inspect OP3 Xacro under `src/ROBOTIS-OP3-Common/op3_description/urdf/`, relevant launch and RViz configs, and `src/gazebo_pose_tf/src/gazebo_pose_tf.cpp` if present. Verify paths and tracking first.

## Workflow
1. Confirm ROS distribution, Gazebo/SDFormat versions and package APIs in the active container.
2. Derive frame names, parent-child direction, static/dynamic ownership, units and coordinate conventions from current descriptions and code. Do not treat a historically observed tree or topic as current runtime truth.
3. For pose conversion, trace Gazebo entity selection, source pose topic/message, timestamps, frame IDs, quaternion ordering, coordinate convention, ROS broadcaster and output parent/child. Verify transform composition rather than guessing.
4. For model edits, preserve Xacro/URDF/SDF separation and check joints, inertias, limits, transmissions, Gazebo tags and resource paths against actual consumers. Do not transplant Classic tags into modern Gazebo without verifying support.
5. Validate with appropriate parsing/build/runtime checks when requested; identify source checks separately from live TF verification.

Do not invent frames or publish transforms from assumptions. Never command physical robot joints.
