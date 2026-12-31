# MJ-ROS-002 — Robot State Publication and Simulation Synchronization

In progress, 2026-12-30 UTC. Extend the existing native adapter with measured joints, IMU, simulation clock and URDF-based internal TF. The Gazebo compatibility topics are `robotis_op3/joint_states` and `robotis_op3/imu`. The native model has gyro, accelerometer and quaternion sensors at the `imu` site. Inspect their alignment and sample a separate MuJoCo data buffer at the publication boundary to preserve the frozen Walker.

Implementation and validation checkpoint. State output runs after each Walker step. The Euler sensor buffers lag one physics step, so IMU uses an independent integration-state snapshot and forward evaluation. Joint data and IMU share simulation timestamps. The Xacro supplied all 23 internal TF edges in the localhost ROS test. Default 50 Hz and configured 30/15 Hz sampling passed, including same-time comparison of received joint samples and TF angles. Standalone replay matched at every cycle for forward, turn and zero. Final dependency and throughput checks are running.

## Completed

- Added `state_publication.py` and updated the existing adapter, launch file and package metadata under `src/ROBOTIS-OP3-Simulations/op3_mujoco_ros2/`. The robot description is the unchanged OP3 Xacro in its non-Gazebo form. It supplies all internal TF through one `robot_state_publisher` with simulation time.
- Ran a targeted `colcon build --packages-select op3_mujoco_ros2 --symlink-install`, expanded the Xacro and ran [check_model.py](../../experiments/MJ-ROS-002/check_model.py). Verified all 20 names, axes, hinge references and addresses. Confirmed local specific force and gyro signs, quaternion order, startup clock and the Euler pre-integration sensor timing. The isolated sample refresh left live state and policy observation buffers intact.
- Ran [check_topics.py](../../experiments/MJ-ROS-002/check_topics.py) in domain 174 with localhost-only discovery. Both default 50 Hz and configured 30/15 Hz passed. Received joint states matched native positions and velocities at the same stamps. All 23 TF edges came from one publisher. TF angles agreed within 4.5e-16 rad. Clock/TF disable left joint output functional. The volatile time-zero clock was verified in the capture fixture, and the live ROS monitor first observed a later tick after discovery.
- Ran the MJ-ROS-001 validation in domain 173. All forward, turning and zero comparisons remained exact across 500 cycles per trial. Live validation, watchdog, keyboard and viewer passed. The untraced forward trial with state output and TF enabled reached 74.13×. Headless paced topic trials were approximately 1.000×.
- The first launch smoke exposed a nonexistent `qos_profile_clock` import in this rclpy version. Replaced it with an explicit depth-one best-effort profile and reran simulation. All 89 native payload hashes verified. Native `pip check` and the system CvBridge conversion and serialization probe passed.
- Added [report](../../experiments/MJ-ROS-002/MJ-ROS-002.md) and measured JSON under `experiments/MJ-ROS-002/`. Raw traces and logs are in `build/mj-ros-002/`. Updated the shared handoff, progress, decisions and next steps.

IMU orientation is idealized, including world-referenced yaw. ROS tests cover one OP3 in the native ball-free scene. No complete downstream localization stack was tested. Stop at MJ-ROS-002.

Last updated 2026-12-30 UTC.

## Completion handoff, preserved 2026-12-31

Completed on 2026-12-30 according to the outgoing current-task summary. The report records default 50 Hz and configured 30/15 Hz ROS checks, all 23 internal TF edges, exact comparisons for three 500-cycle runs, and paced 1.000× and untraced headless 74.13× with state and TF enabled. Scope is one ball-free OP3 with idealized orientation. DOCS-001 takes precedence before the planned MJ-ROS-003 milestone.

[Final report](../../experiments/MJ-ROS-002/MJ-ROS-002.md)
