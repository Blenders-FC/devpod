---
name: ros2-gazebo-integration
description: Use when tracing or changing ROS 2 and modern Gazebo communication, including ros_gz bridges, clocks, sensors and entity data in BlendersFC.
---

# ROS 2 and Gazebo integration

## Read first
- Follow `AGENTS.md` and `docs/architecture/ros2-gazebo-integration.md`; consult `docs/architecture/simulation-architecture.md` and `docs/development/known-issues.md` too.
- Inspect the actual bridge YAML, launch files, package manifests, Gazebo systems and custom nodes. The repository's `rf_gz_bridge` package/configuration and `gazebo_pose_tf` source are particularly relevant where present.

## Workflow
1. Verify active container, ROS distribution, Gazebo version, installed `ros_gz`/transport/message packages and actual repository revisions. Do not assume Jazzy/Harmonic minor versions from historical notes.
2. For each data path, identify publisher, transport, bridge direction, exact Gazebo and ROS message types, topic/remapping, QoS, clock and frame semantics from source or runtime introspection.
3. Distinguish Gazebo Transport topics from ROS graph topics. Verify bridge direction and message support against installed versions; do not invent topic names or rely on Classic `gazebo_ros` APIs.
4. Trace launch ordering and namespaces. Inspect the behavior of custom direct Gazebo Transport clients separately from `ros_gz_bridge`.
5. Verify with source inspection and, when in scope and available, ROS/Gazebo runtime introspection. State whether claims are source-verified or runtime-verified.

Do not issue physical-robot commands, publish actuator topics, or install bridge packages without explicit authorization. See project docs for current topic/frame evidence.
