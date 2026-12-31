# Subsystem directory

Read the [system overview](system-overview.md) for the command and feedback flows. Source links below point into the expected populated workspace. The outer repository and the imported source checkouts have separate history. [Source and setup](../development/environment-setup.md#source-ownership-and-reproduction)

| Subsystem | Authoritative engineering guide | Implementation entry points |
|---|---|---|
| OP3 model, kinematics and classic control | [OP3 stack](op3-stack.md) and [kinematics](../theory/README.md#1-frames-and-kinematics) | [Xacro](../../src/ROBOTIS-OP3-Common/op3_description/urdf/robotis_op3.urdf.xacro), [manager launch](../../src/ROBOTIS-OP3/op3_manager/launch/op3_manager.launch.py) |
| Gazebo scene, actuators, sensors and ROS bridge | [Gazebo architecture](simulation-architecture.md), [interface reference](ros2-gazebo-integration.md) | [launch](../../src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/launch/robot_sim.launch.py), [configuration](../../src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/config/) |
| Native MuJoCo, state and timing | [MuJoCo adapter](mujoco.md) | [launch](../../src/ROBOTIS-OP3-Simulations/op3_mujoco_ros2/launch/velocity_adapter.launch.py), [adapter and publisher](../../src/ROBOTIS-OP3-Simulations/op3_mujoco_ros2/) |
| Pretrained walking and heading feedback | [Policy contract](rl-walking-policy.md), [Gazebo runbook](rl-walking-operations.md) | [runtime and tests](../../src/rl_walking_policy/) |
| Teleoperation | [Gazebo keyboard](op3-keyboard.md), [MuJoCo command mapping](mujoco.md) | [walking package](../../src/rl_walking_policy/), [MuJoCo adapter](../../src/ROBOTIS-OP3-Simulations/op3_mujoco_ros2/adapter.py) |
| Reference actuator research | [Backend design and configuration](../../src/op3_reference_actuator/README.md), [contact result](../../experiments/RL-FIDELITY-011/README.md) | [plugin source and configuration](../../src/op3_reference_actuator/) |
| Robot/ball/field visualization | [Visualization guide](visualization.md) | [pose bridge](../../src/gazebo_pose_tf/), [field marker publisher](../../src/soccer_field_viz/) |
| Gazebo field placement and reset | [Service, configuration and verification guide](../../src/op3_gazebo_utils/README.md) | [utility](../../src/op3_gazebo_utils/), [service interfaces](../../src/op3_gazebo_utils_interfaces/srv/) |
| Behavior, perception, localization and hardware integration | [OP3 stack](op3-stack.md) | [Behavior tree](../../src/movement_pkg/behavior_trees/init_check.xml), [legacy vision](../../src/vision_pkg/), [Robotis modules](../../src/ROBOTIS-OP3/) |
| Development environment | [DevPod setup](../development/environment-setup.md), [GPU comparison](../development/gpu-and-no-gpu.md) | [DevContainer definition](../../.devcontainer/), [import manifest](../../repos.repos) |
