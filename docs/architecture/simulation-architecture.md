# Simulation architecture

## Launch sequence

**Verified in source** (`src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/launch/robot_sim.launch.py`):

1. Resolve `op3_description` and `op3_gazebo_ros2` from the ament package index.
2. Set `GZ_SIM_RESOURCE_PATH` to the simulation package, its `worlds` directory, and the parent of the OP3 description package.
3. Start `ros_gz_sim`'s `gz_sim.launch.py`. The default `world` launch argument is `worlds/robocup09_spl_field/model.sdf`; The inspected launch passes `-v 4 -r`. GUI/display behavior depends on the selected container and Gazebo runtime.
4. Process `robotis_op3.urdf.xacro` with `use_sim=true`; start `robot_state_publisher` with `robot_description` and spawn the robot named `robotis_op3` at `(0, 0, 0.285)`.
5. Spawn `soccer_ball` by default (`spawn_ball` defaults to `true`) at model pose `(0, 0, 0.11)`.
6. On robot spawn process exit, load `joint_state_broadcaster`, then load `robotis_op3_position` active.
7. Start the `ros_gz_bridge` parameter bridge and `rf_gz_bridge_node`.

The launch source calls the model file `field_world` although it is an SDF `<model>`, not an SDF `<world>` document. The [GZ-UTILS-001 report](../../.ai/tasks/GZ-UTILS-001.md#verification-and-reproduction) records the default-field input working as world `default` in the GPU DevPod with Gazebo 8.16.0. This establishes that particular launch and environment combination.

## World and field

The default field file is `worlds/robocup09_spl_field/model.sdf` (SDF 1.5). It defines a static model with a 7.40 × 5.40 m plane at z=0.01. The painted outer boundary is centered at `(0,0)` and spans approximately x = ±3.0 m and y = ±2.0 m: sideline visuals are 6.05 m long at y = ±2; endline visuals are 4.05 m long at x = ±3. The remaining surface dimensions therefore exceed the painted rectangle. The SDF includes penalty-area lines, goals, posts, nets, and meshes/materials. It does not declare a top-level world or physics engine in this file.

The `world` launch argument can select another path, but other world assets and arbitrary model combinations were not tested.

## OP3 model

`op3_description/urdf/robotis_op3.urdf.xacro` defines a `base` link fixed to `body_link`, articulated arm, leg, and head Xacro structures, and includes the Gazebo Xacro. With `use_sim=true`, the Gazebo/control macro is included. The simulation launch provides the initial model pose and the ROS 2 control path. The simulation-specific Xacro has joint-state publisher and camera/IMU sensor declarations; see [ROS-Gazebo integration](ros2-gazebo-integration.md).

The default `actuator_backend:=velocity` uses the existing Gazebo control path. The opt-in `reference` backend needs DART and a 1 ms step and remains experimental after the touchdown safety stop. [Actuator design](../../src/op3_reference_actuator/README.md) · [Failed touchdown](../../experiments/RL-FIDELITY-011/README.md)

## Ball model and physics

`robocup_3Dsim_ball/model.sdf` defines a dynamic `soccer_ball` model and a `soccer_ball_link` with a local pose `(0.4, 0, 0.12)`. The link has a sphere collision radius 0.11 m, mass 0.162 kg, and diagonal inertia entries 0.00078408 kg·m². It sets linear and angular velocity decay to 0.2, ODE friction coefficients `mu` and `mu2` to 0.8, and bounce restitution 0.1 with threshold 0.1. A custom `libSoccerBallRollingResistance.so` plugin is configured with target link `soccer_ball_link`, mass 0.162, and rolling force 0.03; the source is `src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/src/soccer_ball_rolling_resistance.cc`.

The launch places the model origin at `(0, 0, 0.11)` while the link has a local offset `(0.4, 0, 0.12)`. The custom marker node independently applies that link offset to the model pose. The resulting initial visible/link center is therefore not at the field origin. The field utility report confirms the ball was present and reachable in the tested scene. Test plugin loading and ball deceleration separately to characterize rolling-contact behavior.

## Custom and upstream components

`op3_gazebo_ros2` and `rf_gz_bridge` are part of the repository listed as `ROBOTIS-OP3-Simulations` in `repos.repos`. `gazebo_pose_tf` and `soccer_field_viz` are separate manifest entries and custom BlendersFC packages. `movement_pkg` and `vision_pkg` are also separately listed. See [source ownership](../development/environment-setup.md#source-ownership-and-reproduction) for tracking and reproducibility limits.

## Build, run and extend

From the sourced GPU DevPod, build the affected simulation and description packages, then use `ros2 launch op3_gazebo_ros2 robot_sim.launch.py` for the classic field route. Configure `use_rf_bridge:=false` for a direct full-array command owner. For an empty world and a known test command, follow the [first simulation tutorial](../getting-started/first-simulation.md). For resetting experiments, use the [placement runbook](../../src/op3_gazebo_utils/README.md).

Check modified models with `gz sdf -k`, verify entities and controllers after launch, and compare pose, motion and timestamps with the intended contract. Inspected entry points include the [launch](../../src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/launch/robot_sim.launch.py), [worlds](../../src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/worlds/) and [bridge settings](../../src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/config/bridge_parameters.yaml). Extending scenes or sensors requires checking the matching ROS consumers and coordinate conventions. [Physics and contact](../theory/README.md#2-dynamics-contact-and-balance) · [Backend decision](../decisions/README.md#rl-fidelity-010--reference-actuator-as-an-opt-in)
