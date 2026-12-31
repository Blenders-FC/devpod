# MJ-ROS-003 — MuJoCo Soccer Environment and Reset Utilities

The existing launch defaults to `scene:=reference`. Select `scene:=soccer` for one OP3, a marked field, two visual goals, a physical ball and reset services. The native runtime remains Python 3.12.3 with MuJoCo 4.2.0 and NumPy 2.6.0. All 89 archive payload hashes verified.

## Scene and state

The soccer model is composed in memory from the archived XML using the same asset basename precedence as the native runner. All 48 meshes resolve. The original floor remains the single collision plane at **Z = 0**. A noncolliding green surface covers **7.40 × 5.40 m**, centered at the origin. X runs along the field length, Y along its width, and Z points up. OP3 zero yaw faces +X. Painted endlines are at X = ±3.00 m and sidelines at Y = ±2.00 m. The center line is at X = 0, the approximate center-circle radius is 0.56 m, and penalty areas extend to X = ±2.40 m and Y = ±1.50 m. Simplified goal posts are centered at Y = ±0.70 m. The green surface, lines, and goals have collision masks 0/0. The underlying plane extends beyond the painted boundary. [Gazebo field source](../../src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/worlds/robocup09_spl_field/model.sdf)

| Quantity | Default |
|---|---:|
| Ball radius | 0.11 m |
| Ball mass | 0.162 kg |
| Principal moments | 0.00078408 kg·m² each |
| Sliding / torsional / rolling friction | 0.50 / 0.005 / 0.0001 |
| Contact dimension | 6 |
| Contact reference and impedance | `solref=[0.02,1]`, `solimp=[0.9,0.95,0.001,0.5,2]` |

The Gazebo SDF matches the radius, mass and inertia. Its model origin differs from the sphere center by a link offset. MuJoCo places the sphere by **center** coordinates. The ball is a sphere with the free joint `soccer_ball_free`. The original benchmark used `[2.8,2.3,0.112]` m to keep the ball away from the walking fixtures. Current launches place the ball in front of the robot by default. With automatic inertia, radius or mass changes recompute each moment as \(2mr^2/5\). An explicit principal-inertia override must be positive and satisfy the inertia triangle inequality. [Gazebo ball source](../../src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/robocup_3Dsim_ball/model.sdf)

The ball geometry has generic masks 0/0 and uses explicit contact pairs with the floor and `l_foot1`, `l_foot2`, `r_foot1`, `r_foot2`. This preserves the reference robot-floor collision rules. The ball interacts physically with the feet. Other body collision meshes participate in reset overlap checks. Friction and contact values are provisional MuJoCo settings. Gazebo's ODE friction, restitution, velocity decay and rolling plugin are separate models. [MuJoCo contact pairs](https://mujoco.readthedocs.io/en/latest/XMLreference.html#contact-pair)

The soccer state has 34 positions and 32 velocities. Measured zero-based ranges are OP3 base `qpos[0:7]` and `qvel[0:6]`, hinges `qpos[7:27]` and `qvel[6:26]`, and ball `qpos[27:34]` and `qvel[26:32]`. Runtime lookup uses the free-joint names and resolves actuator names to their hinge transmissions. The archived Walker receives the original robot-only 27-coordinate view and retains its 147-float observation, action order, reset history and fall guard. It steps the composed state five times at 4 ms per 20 ms policy cycle. Model fixtures checked original masses, inertias, geoms, robot-floor parameters, sensors, actuator parameters and solver settings.

## Reset services and debug output

Interactive soccer mode exposes the following services under `<namespace>/op3_mujoco/`. They reuse the types from the existing placement tools. `SetPose` and `SetScene` use meters and yaw in radians. Robot placement is planar, with the keyframe's torso height of 0.243584 m. Set robot Z to 0 as shorthand or explicitly to that height. Ball X/Y/Z refer to the sphere center.

| Service | Type | Operation |
|---|---|---|
| `reset_robot` | `std_srvs/srv/Trigger` | Reset OP3 to launch-default pose |
| `set_robot_pose` | `op3_gazebo_utils_interfaces/srv/SetPose` | Reset OP3 at requested X/Y/yaw |
| `reset_ball` | `std_srvs/srv/Trigger` | Reset ball to launch-default center and zero yaw |
| `set_ball_pose` | `op3_gazebo_utils_interfaces/srv/SetPose` | Reset ball at requested center and yaw |
| `reset_all` | `std_srvs/srv/Trigger` | Reset both entities to launch defaults |
| `set_scene` | `op3_gazebo_utils_interfaces/srv/SetScene` | Reset both entities in one transaction |

The simulation owner stages and validates each request at a policy boundary. The service returns success after committing and includes the commit's simulation time. Invalid coordinates, insufficient ball clearance, out-of-surface starts and robot-ball overlaps return a reason and leave live state intact. Robot reset restores the floating base and measured joint state, zeros velocities and controls, clears relevant force and solver warm-start state, seeds the policy history, and clears the command lease. Fresh requests can be accepted after the commit. Ball reset clears linear and angular velocities. Full reset reconstructs the startup state. Live resets preserve ROS time and a separate episode timer restarts on robot or scene reset. Offline `SoccerWalker.reset(robot, ball, keep_time=False)` restarts the deterministic episode at time zero. Timeline mode takes commands from its fixture. Real-time soccer pauses on a fall and remains available for reset.

Enable `debug_ground_truth:=true` for stamped `diagnostic_msgs/msg/DiagnosticArray` on `~/soccer_state`, with reliable volatile depth 5. Its JSON-encoded key values contain world XYZ, robot XYZW orientation, world-frame ball velocities, last-substep contact partners, episode time, reset event and fall status. Debug also emits the committed pose at reset boundaries, where its stamp can match the previous control sample. Normal joint, IMU, clock and internal TF publication resume on the next step. The debug frame label is `mujoco_world` and is outside the TF tree.

## Build, run and reproduce

Run from the workspace root in Bash. Use domain 175 with localhost discovery for the adapter and clients. The existing system OpenCV environment stays separate.

```bash
source /opt/ros/jazzy/setup.bash
source install/local_setup.bash
colcon build --packages-select op3_mujoco_ros2 --symlink-install
source install/local_setup.bash
unset ROS_LOCALHOST_ONLY
export ROS_DOMAIN_ID=175 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ROS_STATIC_PEERS=''
ros2 launch op3_mujoco_ros2 velocity_adapter.launch.py namespace:=/mj_soccer \
  scene:=soccer debug_ground_truth:=true
```

The launch also accepts `gui:=true`, `realtime:=false` with a timeline, `robot_pose:='[x,y,yaw]'`, `ball_position:='[x,y,z]'`, `ball_radius`, `ball_mass`, `ball_inertia`, `ball_friction` and `ball_solref`. Use JSON `null` for automatic inertia or for ball Z of radius plus 2 mm. In another terminal using the same setup:

```bash
ros2 service call /mj_soccer/op3_mujoco/reset_all std_srvs/srv/Trigger '{}'
ros2 service call /mj_soccer/op3_mujoco/set_robot_pose op3_gazebo_utils_interfaces/srv/SetPose \
  '{x: 0.35, y: -0.4, z: 0.0, yaw: 0.7}'
ros2 service call /mj_soccer/op3_mujoco/set_ball_pose op3_gazebo_utils_interfaces/srv/SetPose \
  '{x: 0.27, y: 0.07, z: 0.112, yaw: 0.0}'
ros2 topic echo /mj_soccer/op3_mujoco/soccer_state --once
```

For independent automated checks:

```bash
mkdir -p build/mj-ros-003
runtime=src/ROBOTIS-OP3-Simulations/.native-runtime
MUJOCO_GL=disable OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 \
  "$runtime/venv/bin/python" experiments/MJ-ROS-003/check_scene.py > build/mj-ros-003/model.json
/usr/bin/python3 experiments/MJ-ROS-003/check_ros.py build/mj-ros-003
(cd "$runtime/op3_mujoco_runtime" && sha256sum --quiet -c SHA256SUMS)
```

## Measured results

Each reference and soccer run finished 500 policy and 2,500 physics steps with no fall. The default reference adapter matched the standalone archive exactly. With the ball outside the interaction region, soccer differed by the following maximum absolute per-cycle components.

| Trial | Action | Joint position (rad) | Base position (m) | Torso quaternion component |
|---|---:|---:|---:|---:|
| Forward | 1.34e-5 | 2.44e-6 | 6.39e-6 | 1.41e-6 |
| Turning | 3.73e-7 | 6.96e-8 | 3.56e-8 | 1.25e-8 |
| Zero | 1.21e-4 | 4.75e-5 | 3.57e-6 | 7.09e-6 |

The visual-only control with native controls reproduced reference positions and velocities bit-for-bit over 500 cycles. Adding the free body introduced the first differences at about 1e-19 in robot state before ball contact. The soccer robot trajectories were identical with the ball settled versus airborne for all three trials, isolating the difference to the expanded model's numerical path. There was no solver retuning. The default ball settled at Z = 0.109973 m with negligible velocity.

In two one-second native smoke trials at forward input 0.40 m/s, the ball started at `(0.27,+0.07,0.112)` or `(0.27,−0.07,0.112)` m. The first observed foot contacts were at 0.62 s and 0.50 s. Ball XY displacement was `(+0.122,−0.024)` and `(+0.256,−0.007)` m, respectively. Both foot pairs and the floor generated contacts. Neither trial fell.

Live ROS service tests verified default, custom and combined resets, zero ball velocities at commit, clearing a current command, rejection of invalid requests, and continued joint/IMU/clock and 23-edge TF publication with monotonic timestamps. Repeated offline resets reproduced the same state and policy history exactly. A separate reference state/TF recheck passed. The untraced soccer forward benchmark with state and TF enabled reached 66.03× real time. Paced soccer achieved 1.000×. A software passive viewer run with customized robot pose and ball size/mass completed and shut down cleanly. Exact metrics are in the [results JSON](results.json).

Added `soccer_scene.py` and `soccer_services.py` and updated the adapter, launch file, CMake install and package manifest. The [scene fixtures](check_scene.py), [ROS checks](check_ros.py) and raw logs in `build/mj-ros-003/` capture the evidence. All 89 native payload hashes, the runtime dependency check and the system CvBridge probe passed. The ball model is uncalibrated and experiments cover short approaches only. Goal and line interactions, hardware transfer and downstream perception are outside this milestone.

## Front spawn and rolling resistance follow-up

The default ball center is `[0.50,0.0,0.112]` m at the default OP3 pose. Automatic placement follows the initial robot heading, uses at least 0.50 m of forward distance, and increases clearance for oversized balls. An explicit `ball_position:='[x,y,z]'` remains a world-coordinate override. Resetting the ball or complete scene returns it to its launch-defined position.

Soccer mode ports the Gazebo plugin's wrench calculation into the MuJoCo physics loop. At each 4 ms substep it applies a horizontal force of up to 0.03 N against the ball's motion, capped at mass × speed / timestep. Angular damping of 0.0008 N·m·s opposes spin. The ball's local angular velocity is rotated into the world frame before applying the torque. As in the Gazebo plugin, the force law also applies while airborne. The original MuJoCo contact friction remains in use. Set `ball_rolling_force:=0.0 ball_angular_damping:=0.0` to disable the extra wrench. [Gazebo source](../../src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/src/soccer_ball_rolling_resistance.cc) · [MuJoCo free-joint conventions](https://mujoco.readthedocs.io/en/stable/)

In a matched ground test starting at 0.80 m/s, ball speed after 0.5 s was 0.629 m/s with the wrench and 0.799 m/s with it disabled. The airborne fixture verified the force cap, torque frame, and vertical motion. A 1.5-second forward run at 0.40 m/s policy input contacted the default-spawn ball on cycle 53 and moved it 0.155 m forward without a fall. Live ROS reset returned the ball to the new default, and the no-contact and reference replays passed again. Headless throughput was 55.04× unpaced and 1.000× paced. The force law is ported, and cross-engine rolling trajectories and physical-ball calibration remain unmeasured. [Follow-up measurements](rolling-resistance-results.json)
