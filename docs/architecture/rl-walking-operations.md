# Operating and maintaining the Gazebo OP3 policy

Use the GPU DevPod and the workspace at `/home/ws`. The measured experiment used ROS 2 Jazzy, Gazebo Sim 8.16.0 and the installed empty world. Build and launch commands, the checkpoint hash and all joint indices are in the [deployment guide](rl-walking-policy.md). Recorded outcomes and measurement definitions are in the [experiment record](rl-walking-evidence/README.md).

[Package source walkthrough — follow one sensor frame through to the controller](../../src/rl_walking_policy/README.md)

## What must be present

| Component | Source within the workspace | Role |
|---|---|---|
| Simulation entry point | `src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/launch/robot_sim.launch.py` | Starts Gazebo, spawns the Xacro robot, launches the ROS/Gazebo bridge and loads the controllers. |
| Model and actuator settings | `src/ROBOTIS-OP3-Common/op3_description/urdf/` | Defines joint axes, collision geometry, inertia, IMU and the Gazebo position gain. |
| Controller and bridge configuration | `src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/config/` | Declares the 20-element controller order and Gazebo-to-ROS topic mappings. |
| Inference and ROS adapter | `src/rl_walking_policy/rl_walking_policy/` | Separates the actor (`policy.py`), observation history (`observation.py`), joint ordering (`mapping.py`) and ROS lifecycle (`node.py`). |
| Trial launch | `src/rl_walking_policy/launch/policy_sim.launch.py` | Selects the world, command owner, velocity command and gain. Uses one OpenBLAS thread for the policy process. |

The workspace contains nested ROBOTIS checkouts and local changes. Root Git status alone cannot tell whether the robot and simulation modifications are present in a new clone. Check the nested repositories too. Gazebo resolves files from the sourced install overlay, so rebuilding after a source edit is part of reproducing a change.

## Runtime contract

```text
Gazebo IMU and joint positions → ros_gz_bridge → timestamp pairing
 → 3 × 49 observation history → normalized NumPy actor → 20 joint targets
 → controller-order permutation → robotis_op3_position → simulated joints
```

| Frame indices | Reference signal | ROS source or maintained state | Conversion |
|---|---|---|---|
| 0–2 | Gyroscope | IMU angular_velocity | IMU frame, rad/s, xyz. |
| 3–5 | Up-vector | IMU orientation | Normalize quaternion and take column 3 of the IMU-to-world rotation. Upright is (0, 0, 1). |
| 6–8 | Joystick command | Requested vx, vy, yaw rate | m/s, m/s, rad/s. Forward speed comes from the request. With track_line enabled, yaw rate includes relative IMU heading feedback. Lateral speed follows the request. |
| 9–28 | Joint deviation | JointState name and position | Gather by checkpoint actuator name, drop the actuator suffix, subtract the matching stand angle in radians. |
| 29–48 | Action memory | Node's normalized actor outputs | Zero on reset. After actions A then B, the following frame reports A. |

The actor uses measurements from the current frame and two older frames to respond to motion over roughly 40 ms. Clipping to ±100 applies to frame values before stacking. Standardization uses the checkpoint statistics for each of the 147 input slots. The network dimensions are 147 → 128 → 128 → 128 → 128 → 40. Each hidden layer applies swish. The first 20 linear outputs encode the actor means. Applying tanh gives the normalized actions. Each target in radians is the corresponding stand angle plus 0.3 times that action. The existing forward controller receives positions and implements tracking in Gazebo. Changing simulator gain alters tracking response even if the observation and network are identical.

## What to expect after launch

| Phase | Observable behavior | Transition |
|---|---|---|
| Waiting | Checkpoint loads. Simulation time must advance and both sensors must supply valid samples. | A usable pair starts the standing transition. |
| Standing | Ramp from measured joint angles toward the default over 1 simulated second. | Require max joint error ≤0.08 rad, angular speed ≤0.10 rad/s and tilt ≤0.08 rad for 0.5 s. The settle timeout is 8 s after the ramp. |
| Walking | Reset observation memory, then publish one full target array for each accepted IMU frame. | Stop on invalid data or excessive tilt. A positive duration counts from policy activation. |
| Stop and standby | For a normal stop, ramp the actor command toward zero over a nominal 0.50 simulated seconds, then interpolate the last joint target to the default over 1 s. Invalid or expired commands enter cooldown directly. | External-command mode returns to its stand/READY sequence. Record the outcome before stopping the launch. |

The pair tolerance is 5 ms. A duplicate IMU timestamp cannot advance the history twice. The default maximum sensor age is 120 ms. Backward time or a sufficiently far future sensor stamp during operation disables policy output. Simulation pauses suspend the simulation-time loop. After a reset or fault, use a fresh launch and stand transition. Stopping the policy publisher alone can leave the controller holding the last target. There is no separate emergency-stop service or per-step walking-target slew limiter in this adapter.

## Launch options

| Launch argument | Default | Interpretation |
|---|---|---|
| track_line | true | Hold the initial IMU heading during forward walking. Sideways displacement is unobserved. Set false for a fixed joystick request. |
| command_vx | 0.20 | Requested forward speed in m/s. Lateral and yaw defaults are zero. Heading hold can adjust yaw during pure-forward walking. |
| duration | 10.0 | Active seconds. Use 12.0 for the recorded experiment. Zero enables continuous operation. |
| position_gain | 0.015 | Trial-specific Gazebo position gain. Applied during model expansion at launch. |
| world | Installed empty.sdf | World file passed to the existing robot simulation. |
| spawn_ball | false | Keeps the walking experiment on the empty plane without the ball. |

Launching the standalone node has different defaults and can select the per-joint interface. Use the packaged launch to reproduce the measured command path. A second publisher to the controller array can overwrite an entire policy target between inference steps.

## Diagnosing a stalled or failed trial

Run diagnostics from a sourced second terminal using the same ROS domain and Gazebo partition as the launch. These are diagnostic commands for a future incident. The historical clock timeout has no established root cause.

```bash
ros2 pkg prefix op3_description
ros2 pkg prefix op3_gazebo_ros2
ros2 launch rl_walking_policy policy_sim.launch.py --show-args
gz topic -i -t /clock
gz topic -i -t /world/empty/clock
timeout 5 ros2 topic echo /clock --once
ros2 topic info -v /robotis_op3/imu
ros2 topic info -v /robotis_op3/joint_states
ros2 control list_controllers
ros2 topic info -v /robotis_op3_position/commands
```

- **No inference, ROS time stays zero.** Check for advancing clock messages on both sides of the bridge. A Gazebo publisher appearing in discovery establishes an endpoint, but delivery requires observing changing timestamps. Inspect the bridge configuration and partition/domain of the running processes. The recorded packaged timeout occurred before a single action.
- **Stand transition times out.** Confirm the position controller is active and subscribed, then inspect measured posture and torso motion through the settle interval. A quiet joint vector can coexist with a pitching torso.
- **Stale or mismatched samples.** Compare header times with ROS simulation time and each other. Record maximum skew and gap. One missed 20 ms sample produced a 40 ms gap in an earlier completed trial.
- **Tilting or veering after activation.** Preserve the first observation, effective gain in the Gazebo log, action history and world pose. Check order, signs and tracking before changing the checkpoint or interpreting yaw drift as a friction problem.
- **Harness timeout or log truncation.** Record the phase and both clocks. A wall timeout does not establish simulation duration. A trajectory ending early cannot establish displacement over the remaining walking interval.
- **Managed shell fails with the bubblewrap loopback error.** This was observed before command execution, including for trivial shell commands. Approved DevPod execution worked. The outer sandbox's namespace setup remains a separate tooling issue. No permanent runner configuration fix has been verified.

## Verification and remaining scope

```bash
cd /home/ws
source /opt/ros/jazzy/setup.bash
source install/setup.bash
sha256sum ~/.local/share/blendersfc/rl-walking/baseline/policy.npz
gz sdf -k src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/worlds/empty.sdf
colcon test --packages-select rl_walking_policy
colcon test-result --test-result-base build/rl_walking_policy --verbose
```

The initial synchronized walking milestone reported seven tests passing. Later changes have separate [task-scoped results](../research/README.md#gazebo-walking-and-actuation). Six covered checkpoint loading and dimensions, NumPy inference against the reference expression, bounded targets, joint mapping, history/action memory, and invalid values. The seventh exercised synchronized timing, duplicate suppression and stale data. A separate comparison against the original humanoid-companion code gave identical stacks and actions over 128 seeded frames. Runtime pose evidence supplies the separate locomotion check.

The next unresolved observation is intermittent ROS clock delivery at startup. Compare a failed and a successful launch from process start through the first sensor pair. For gait characterization, retain all starts and measure world displacement, yaw, maximum tilt, joint limits, sample gaps and cooldown outcome separately for each velocity or surface. Current measurements cover the baseline policy in the empty world over 12 seconds at the final operating point.
