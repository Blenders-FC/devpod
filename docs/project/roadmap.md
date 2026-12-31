# Project status and roadmap

**Implemented** means present in the inspected workspace. **Reported verified** identifies the scope of earlier measured runs. **Experimental** marks an implementation with limited or adverse evidence. **Planned** describes work still to come. DOCS-001 checked documentation against files and reports.

| Capability | Status and scope |
|---|---|
| Gazebo OP3, field and ball | Implemented. Earlier field placement tests exercised the robot and ball in an isolated Gazebo 8.16.0 field run. This evidence covers the utility's measured placement/reset contract. [GZ-UTILS-001](../../.ai/tasks/GZ-UTILS-001.md) |
| Gazebo pretrained walk, directional teleoperation and heading feedback | Implemented, reported verified for bounded empty-world trials in GPU DevPod. Tracking, startup delays and cooldown faults are recorded. [Walking evidence](../research/README.md#gazebo-walking-and-actuation) |
| Gazebo reference actuator | Experimental and opt-in. Fixed-base tests met provisional criteria. Free-base touchdown stopped at a safety guard. Velocity remains default. [RL-FIDELITY-010](../../experiments/RL-FIDELITY-010/README.md) · [RL-FIDELITY-011](../../experiments/RL-FIDELITY-011/README.md) |
| Native MuJoCo walk and ROS command/state adapter | Implemented and verified in the reference and single-robot soccer scenes. The soccer scene adds visual field geometry, a physical ball and boundary-owned reset services. Reports cover live and scripted commands, joint state, idealized IMU, simulation time and internal TF. [Native adapter](../architecture/mujoco.md) |
| Gazebo/RViz field and pose markers, camera and IMU | Implemented in source. The complete visualization, frame and camera contract remains runtime-unverified. The walking reports validate the particular sensor streams used by their policy. [Visualization](../architecture/visualization.md) · [Bridge reference](../architecture/ros2-gazebo-integration.md) |
| Behavior, perception, localization and hardware | Classic modules and local behavior source exist. One vision package is legacy ROS 1 and excluded from the Jazzy build. Integrated soccer autonomy, RL hardware transfer and multi-robot play remain unverified. [OP3 stack](../architecture/op3-stack.md) |
| Development environment | GPU DevPod is the primary target with prior measured runs. Clean-source import and no-GPU Gazebo rendering need separate verification. [Environment issues](../development/known-issues.md) |

## Next engineering work

1. **MJ-ROS-003** completed the field, physical ball and reset baseline. Controlled contact experiments can use the reset and debug interfaces. Camera and downstream localization/perception are separate planned stages. [Next steps](../../.ai/NEXT_STEPS.md)
2. Improve reproducibility by establishing ownership and revisions of workspace-only packages, local patches and artifacts, then validate clean provisioning on each DevContainer target. [Known issues](../development/known-issues.md)
3. Keep Gazebo actuator fidelity research paused at the failed touchdown guard. Review constraint impulse and following bias when resumed, then repeat contact and lifecycle gates before gait tests. [Stopped experiment](../../experiments/RL-FIDELITY-011/README.md)
