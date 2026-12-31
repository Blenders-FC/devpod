# MJ-ROS-002 — Robot State Publication and Simulation Synchronization

Completed in the ROS 2 Jazzy DevPod. The MuJoCo adapter publishes measured joint state, body-frame IMU and simulation time. The existing OP3 Xacro supplies all 23 internal TF edges through `robot_state_publisher`. Paced headless execution reached 1.000× real time, and the untraced 500-cycle forward run reached 74.13× with state publication and the TF process enabled.

## ROS interfaces

| Topic | Type | Default cadence | QoS |
|---|---|---:|---|
| `robotis_op3/joint_states` | `sensor_msgs/msg/JointState` | 50 Hz | Reliable, volatile, depth 5 |
| `robotis_op3/imu` | `sensor_msgs/msg/Imu` | 50 Hz | Reliable, volatile, depth 5 |
| `/clock` | `rosgraph_msgs/msg/Clock` | 50 Hz | Best effort, volatile, depth 1 |
| `/tf`, `/tf_static` | `tf2_msgs/msg/TFMessage` | Dynamic capped at 50 Hz, fixed transforms at initialization | Standard `robot_state_publisher` QoS |

The first two names are relative to the launch namespace and match the existing Gazebo topics. Tests covered both best-effort sensor-data subscribers and reliable subscribers, plus topic remaps. No downstream localization stack was exercised. The existing `cmd_vel` input still uses wall-clock command leases.

## Joint mapping

Each URDF name resolves to the same-named MuJoCo hinge by name. The verified mapping is `q_URDF = q_MJ` and `dq_URDF = dq_MJ` for every row. All hinge references are zero radians and all axes match. Positions come from `qpos` in radians, velocities from `qvel` in rad/s. The floating base is excluded and the effort array is empty.

| Joint (URDF and MJCF) | qpos index | qvel index | Axis |
|---|---:|---:|---|
| r_sho_pitch | 12 | 11 | −Y |
| r_sho_roll | 13 | 12 | −X |
| r_el | 14 | 13 | +X |
| l_sho_pitch | 9 | 8 | +Y |
| l_sho_roll | 10 | 9 | −X |
| l_el | 11 | 10 | +X |
| r_hip_yaw | 21 | 20 | −Z |
| r_hip_roll | 22 | 21 | −X |
| r_hip_pitch | 23 | 22 | −Y |
| r_knee | 24 | 23 | −Y |
| r_ank_pitch | 25 | 24 | +Y |
| r_ank_roll | 26 | 25 | +X |
| l_hip_yaw | 15 | 14 | −Z |
| l_hip_roll | 16 | 15 | −X |
| l_hip_pitch | 17 | 16 | +Y |
| l_knee | 18 | 17 | +Y |
| l_ank_pitch | 19 | 18 | −Y |
| l_ank_roll | 20 | 19 | +X |
| head_pan | 7 | 6 | +Z |
| head_tilt | 8 | 7 | −Y |

## IMU and timing

- The `imu` site is at the origin of `body_link` with identity mounting rotation. The native gyro reports local rad/s and the accelerometer reports local specific force in m/s². Upright at rest gives +9.81 m/s² on Z, and a fixed 90° roll gives +9.81 on Y. A rotated free-body fixture with local +1.25 rad/s measured +1.25 on Z and zero specific force in free fall. [REP-145](https://raw.githubusercontent.com/ros-infrastructure/rep/master/rep-0145.rst)
- Orientation is the idealized orientation of `body_link` with respect to the MuJoCo Z-up world. The adapter converts the unit quaternion from MuJoCo `wxyz` to ROS `xyzw`. The OpenCR source uses the same body frame and units, but estimates roll and pitch from filtered acceleration and sets yaw to zero. The simulated orientation includes world-referenced yaw and has no modeled noise, calibration error or hardware filter. All-zero covariance arrays denote unknown covariance. [ROS Imu definition](https://raw.githubusercontent.com/ros2/common_interfaces/jazzy/sensor_msgs/msg/Imu.msg)
- With the current 4 ms Euler integrator, the live sensor buffers belong to the instant before the last integration, while `data.time`, `qpos` and `qvel` have advanced. A rotating fixture confirmed that the native sensor still reported the initial quaternion after one step. At each IMU publication boundary, the adapter transfers the integration state into a separate `MjData` and runs `mj_forward` there. The resulting IMU corresponds to the same current state and stamp as joints. The fixture verified the quaternion at +4 ms and that the live sensor buffer retained its original value. The policy still runs every 20 ms with its original observation update. [MuJoCo computation pipeline](https://mujoco.readthedocs.io/en/stable/computation.html)
- `/clock` and the enabled sensor streams publish at simulation time zero and at their scheduled control boundaries. Stamps are rounded from MuJoCo seconds to ROS nanoseconds. Rates may be set above zero through 50 Hz. A rate that does not divide 50 evenly uses the first control boundary at or after each requested sample time. Matching boundaries share stamps. DDS delivery can arrive in a different order across topics. New subscribers can miss the one-time zero sample due to volatile QoS and discovery time. On shutdown the final published stamp stays at the last completed boundary. Fast testing accelerates simulation time and can overrun wall-time consumers. Stepping and the watchdog use the adapter's own schedule and monotonic wall time.

## TF and kinematics

The launch expands the existing `op3_description` Xacro with `use_sim:=false`, remaps `robot_state_publisher`'s `joint_states` subscription to the adapter output, and sets `use_sim_time:=true`. One publisher owns the internal tree `base → body_link → articulated links`, including `head_pan_link`, `head_tilt_link`, `cam_link` and `cam_gazebo_link`. The IMU uses the existing `body_link` frame. Set RViz Fixed Frame to `base` and the RobotModel description topic to `/mj_state/robot_description` for the example namespace.

URDF and MuJoCo link transforms agreed across the zero pose, the walking keyframe and two asymmetric joint configurations. Maximum link differences were 5.8e-17 m and 1.6e-16 rad with tolerances of 1e-10 m and rad. The egocentric camera origin agreed within 5.6e-17 m. Converting the MuJoCo graphics frame to ROS optical axes with a half-turn around local X matched `cam_link` within 4.7e-7 rad against a 1e-6 rad tolerance. `cam_gazebo_link` is the separate URDF mounting frame. No global transform is supplied. Use one simulation clock and one internal TF owner per ROS domain.

## Build, launch and verify

From the workspace root in Bash, with the MJ-ENV-001 runtime installed:

```bash
source /opt/ros/jazzy/setup.bash
source install/local_setup.bash
colcon build --packages-select op3_mujoco_ros2 --symlink-install
source install/local_setup.bash
unset ROS_LOCALHOST_ONLY
export ROS_DOMAIN_ID=174 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ROS_STATIC_PEERS=''
ros2 launch op3_mujoco_ros2 velocity_adapter.launch.py namespace:=/mj_state
```

The existing `gui:=true` enables the passive viewer. Use `joint_state_topic:=joints imu_topic:=body_imu joint_state_hz:=30 imu_hz:=15` for remapped streams and rates. `robot_state_publisher:=false` leaves internal TF ownership to an external launch. If `publish_clock:=false`, supply a consistent external clock for ROS time consumers or disable the bundled state publisher. In another terminal with the same ROS setup and domain:

```bash
ros2 topic echo /mj_state/robotis_op3/joint_states --once
ros2 topic echo /mj_state/robotis_op3/imu --once
ros2 topic echo /clock --once --qos-profile sensor_data
ros2 run tf2_ros tf2_echo base cam_link
```

The tests used isolated localhost domains 173 and 174.

```bash
out=build/mj-ros-002
mkdir -p "$out"
xacro "$(ros2 pkg prefix --share op3_description)/urdf/robotis_op3.urdf.xacro" use_sim:=false > "$out/op3.urdf"
runtime=src/ROBOTIS-OP3-Simulations/.native-runtime
MUJOCO_GL=disable OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 "$runtime/venv/bin/python" \
  experiments/MJ-ROS-002/check_model.py "$out/op3.urdf" > "$out/model.json"
/usr/bin/python3 experiments/MJ-ROS-002/check_topics.py "$out"
/usr/bin/python3 experiments/MJ-ROS-001/validate.py --output "$out/regression"
ros2 launch op3_mujoco_ros2 velocity_adapter.launch.py namespace:=/mj_state \
  realtime:=false timeline:="$out/regression/forward-timeline.json"
```

## Observed results

- The live ROS test received 50 Hz clock, joint and IMU data with matched default sensor stamps and no regressions. Configured 30 Hz joints and 15 Hz IMU followed the expected boundary schedule. All received joint values matched the native trace at the same stamp, all IMU quaternions were normalized, and all expected TF edges came from one `robot_state_publisher`. Dynamic TF angles matched published joint positions within 4.5e-16 rad. The separate clock/TF-disabled check retained joint output.
- Forward, turning and zero each completed 500 policy and 2,500 physics steps without a fall. Actions, joints, base trajectories, torso quaternions and times were exactly equal to standalone on every cycle. Command validation, watchdog, keyboard and passive-viewer checks passed. Traced fast runs reached 57.55–59.75×. The untraced forward run reached 74.13×, with 0.139 ms mean and 0.164 ms p95 policy cycle computation. This run measures simulator state publication throughput. It does not establish that consumers receive every message at accelerated rates.
- The 89 native payload hashes verified and the venv dependency check passed. System Python NumPy 1.26.4 also passed the existing CvBridge RGB conversion and serialization probe. The simulation still uses the MJ-ENV-001 venv with NumPy 2.6.0.

The adapter package adds `state_publication.py` and updates `adapter.py`, `launch/velocity_adapter.launch.py`, `CMakeLists.txt` and `package.xml`. This experiment adds [model fixtures](check_model.py), [ROS validation](check_topics.py) and [measured results](results.json). Raw logs and traces are under `build/mj-ros-002/`. Tests cover one OP3 and the ball-free native scene.
