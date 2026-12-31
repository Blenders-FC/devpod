> Historical snapshot. See the [archive index](index.md) for provenance and current guidance.

# Pretrained OP3 PPO walking policy deployment

**Empty-world milestone demonstrated.** Five completed 12-second runs at a commanded 0.20 m/s advanced 0.668–0.707 m. One additional packaged launch timed out while waiting for simulation time. Measured forward speed was 0.056–0.059 m/s. Results below include the earlier failed trials and the current operating point.

[Package source walkthrough — follow one sensor frame through to the controller](../../src/rl_walking_policy/README.md)

[Operator and maintainer runbook](../architecture/rl-walking-operations.md) · [Trial ledger, measurements and trajectory plot](../architecture/rl-walking-evidence/README.md)

## Policy and checkpoint

The baseline is from [`YauhenBichel/op3-humanoid-walking-ppo`](https://huggingface.co/YauhenBichel/op3-humanoid-walking-ppo). The Hugging Face repository/model card identifies Apache-2.0 licensing and baseline and staged-shoves variants. The baseline artifact is used; do not use the staged-shoves checkpoint for this initial task.

The locally downloaded checkpoint is kept outside Git at:

`~/.local/share/blendersfc/rl-walking/baseline/policy.npz`

Recorded SHA-256: `9546d5a2a33210157ccb2c8538009794371b33c3fcc800bcb53e5266cd8c343d`.

The reference policy is described as Brax PPO trained in MuJoCo Playground 0.2.0 `Op3Joystick`, with deterministic `tanh(mean)` inference, four 128-unit swish hidden layers, 147 observation values and 20 actions at 50 Hz. PPO trained an actor from reward-based rollouts; deployment evaluates its deterministic actor mean instead of sampling. The checkpoint contains normalization and action metadata used by the NumPy loader. These architecture details are from the model/source inspection; they do not establish Gazebo dynamics equivalence.

Download/setup instructions and artifact verification are implemented in `src/rl_walking_policy`. The binary is intentionally outside Git. Check the package's download helper for the baseline URL and pinned content hash before refreshing it.

## Existing control architecture

The policy uses the existing ROBOTIS OP3 Gazebo model, `gz_ros2_control` and the configured `robotis_op3_position` forward position controller. The controller has 20 configured joints and accepts position targets. The policy node maps checkpoint actuator names to that interface and publishes through the existing control contract; it does not create a second Gazebo simulation or reinterpret position commands as torque/velocity.

`src/rl_walking_policy/launch/policy_sim.launch.py` exposes the existing simulation's `world` argument and defaults to the installed `op3_gazebo_ros2/worlds/empty.sdf`. Policy code, observation building and ROS interfaces are separated in the `rl_walking_policy` package.

## Observation and action contract

The node samples the existing joint-state and IMU ROS interfaces, constructs the policy input/history and runs inference at 50 Hz using simulation time. Checkpoint `obs_mean` and `obs_std` normalize the input; the MLP uses swish hidden activations and deterministic `tanh` output. The joint target is the checkpoint's default pose plus action scale times normalized action, constrained by configured control bounds before mapping by actuator name.

The reference interface includes gyroscope, projected gravity, command velocity, joint positions and previous actions with three-frame history (147 values total). Joint order is critical because an action element controls the actuator at the corresponding checkpoint index; dimension agreement alone cannot validate a permutation. The node performs name-based joint mapping and rejects mismatched metadata rather than silently dropping joints. See `src/rl_walking_policy/rl_walking_policy/` for exact implementation.

The model-card/reference contract and the Gazebo signal types are compatible enough to run the adapter, but residual physical differences remain: IMU/contact behavior, controller stiffness and damping, actuator response, physics integration and latency differ from MuJoCo. Tests validate local inference dimensions, checkpoint loading, action mapping and numerical reference behavior; they do not prove policy stability across Gazebo trials.

## Startup and safety behavior

Before policy activation, the node ramps toward checkpoint `default_pose`, then waits until measured maximum joint error is at most 0.08 rad for 0.5 seconds. It stops if convergence does not occur within the configured timeout. This gate reduced first-policy-step position error from trial cases as high as roughly 1.13 rad to 0.0004–0.0005 rad in observed gated runs.

A finite-duration run ramps from the final gait target toward the checkpoint default pose over a one-second cooldown. The node also checks sensor freshness/validity, finite inputs/actions and falls, and logs action magnitude, joint delta and tilt. Cooldown is not proof of safe recovery; a trial fell during cooldown. Continuous mode stops inference on the fall guard.

## Empty-world physical setup

Initial policy work uses the existing `empty.sdf`, not a parallel world/model. It is configured with a 1 ms physics step, real-time factor 1, 1000 Hz update rate and gravity `0 0 -9.8`. The ground plane now has explicit `mu=mu2=1.5`, zero restitution and ODE contact values (`kp=100000`, `kd=100`, `max_vel=1`, `min_depth=0.001`) matching the OP3 foot contact settings.

The right ankle-roll Xacro had duplicate friction entries including `mu1=9000`; the duplicate high value was removed so its foot friction agrees with the left foot's 1.5 value. The general simulation uses a position proportional gain of 0.02. The PPO launch selects 0.015 for the tested policy. The field model also received explicit idealized ground contact settings for the earlier field evaluation, but it is not the current walking test world. These parameter adjustments reduce obvious surface/control confounds; they do not reproduce MuJoCo contact or prove that physical properties are no longer causal.

## Compatibility mapping

The configured Gazebo command order is the existing 20-joint OP3 controller order, mirrored in the RF bridge configuration. Runtime policy mapping uses checkpoint actuator names; it must remain name-based and validated. The policy's target units are radians and the existing controller accepts position targets. Do not assume equivalent signs, limits, default pose or actuator ordering solely from the OP3 name.

The observation builder uses the existing ROS joint-state and IMU signals. Joint positions and IMU angular rate are available as ROS message fields. Projected gravity is derived from orientation as the IMU’s positive z-axis expressed in world coordinates (the third column of the orientation matrix). IMU frame conventions and Gazebo's dynamics are important residual risks because coordinate/sign errors or latency can strongly alter a feedback gait. The policy's three-frame temporal history helps expose motion trends and gives the actor limited velocity/context information; startup history initialization follows the reference implementation in code.

The expanded URDF and reference MJCF declare identical local axes for all 20 revolute joints. All Gazebo limits are ±2.82743 rad. The exported control range is ±3.141592 rad and the baseline action scale is 0.3 rad. Each reachable target lies inside both limits.

| Policy actuator (checkpoint order) | Gazebo joint | Index in controller array (0-based) | Local positive axis | Default (rad) |
|---|---|---:|---|---:|
| head_pan_act | head_pan | 18 | 0 0 1 | 0.00000 |
| head_tilt_act | head_tilt | 19 | 0 -1 0 | 0.00000 |
| l_sho_pitch_act | l_sho_pitch | 1 | 0 1 0 | -0.53407 |
| l_sho_roll_act | l_sho_roll | 3 | -1 0 0 | 0.87965 |
| l_el_act | l_el | 5 | 1 0 0 | -0.62832 |
| r_sho_pitch_act | r_sho_pitch | 0 | 0 -1 0 | 0.53407 |
| r_sho_roll_act | r_sho_roll | 2 | -1 0 0 | -0.87965 |
| r_el_act | r_el | 4 | 1 0 0 | 0.62832 |
| l_hip_yaw_act | l_hip_yaw | 7 | 0 0 -1 | 0.00000 |
| l_hip_roll_act | l_hip_roll | 9 | -1 0 0 | 0.00000 |
| l_hip_pitch_act | l_hip_pitch | 11 | 0 1 0 | -0.59690 |
| l_knee_act | l_knee | 13 | 0 1 0 | 1.13098 |
| l_ank_pitch_act | l_ank_pitch | 15 | 0 -1 0 | 0.53407 |
| l_ank_roll_act | l_ank_roll | 17 | 1 0 0 | 0.00000 |
| r_hip_yaw_act | r_hip_yaw | 6 | 0 0 -1 | 0.00000 |
| r_hip_roll_act | r_hip_roll | 8 | -1 0 0 | 0.00000 |
| r_hip_pitch_act | r_hip_pitch | 10 | 0 -1 0 | 0.59690 |
| r_knee_act | r_knee | 12 | 0 -1 0 | -1.13098 |
| r_ank_pitch_act | r_ank_pitch | 14 | 0 1 0 | -0.53407 |
| r_ank_roll_act | r_ank_roll | 16 | 1 0 0 | 0.00000 |

Each 49-value frame uses gyro in IMU coordinates (indices 0–2, rad/s), the IMU z-axis in world coordinates (3–5), requested forward/lateral speed and yaw rate (6–8, m/s, m/s, rad/s), measured joint angles minus the default in the table (9–28, rad), and normalized action memory (29–48). The first two frames report zero actions. The frame following action A reports the action preceding A, reproducing the training environment’s update order. Frames are clipped to ±100 and stacked newest first, with zero-filled older frames on reset.

## Build, launch and measure

Run in the GPU DevPod from this checkout. The download helper verifies the baseline digest. Run it once if the checkpoint is missing.

```bash
cd /home/ws
source /opt/ros/jazzy/setup.bash
colcon build --packages-select op3_description op3_gazebo_ros2 rl_walking_policy
source install/setup.bash
ros2 run rl_walking_policy download_op3_walk_policy
ros2 launch rl_walking_policy policy_sim.launch.py command_vx:=0.20 duration:=12.0 |& tee /tmp/op3-walk.log
```

For a pose measurement, start the following capture in a second terminal **before** launch. Both terminals need the same Gazebo partition. Stop capture and launch with Ctrl+C after the node reports cooldown complete.

```bash
gz topic -e -t /world/empty/pose/info > /tmp/op3-walk.pose
# After capture ends
python3 /home/ws/src/rl_walking_policy/tools/summarize_trial.py /tmp/op3-walk.log /tmp/op3-walk.pose
```

The policy launch disables the RF bridge and sends one ordered Float64MultiArray per step to `/robotis_op3_position/commands`. Normal robot simulation still supports the original per-joint RF topics. The node consumes `sensor_msgs/JointState` on `/robotis_op3/joint_states` and `sensor_msgs/Imu` on `/robotis_op3/imu`. One new IMU timestamp triggers at most one inference with a joint timestamp within 5 ms. The simulation-clock watchdog checks stale data. The stand gate also requires angular speed ≤0.10 rad/s and tilt ≤0.08 rad throughout the settle interval. The `position_gain` launch argument sets the existing Gazebo plugin gain for the trial.

Verified commands/results during this work:

- `gz sdf -k src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/worlds/empty.sdf`: valid.
- `colcon build --packages-select op3_description`: succeeded.
- `colcon build --packages-select op3_gazebo_ros2`: succeeded.
- `colcon build --packages-select rl_walking_policy`: succeeded.
- `colcon test --packages-select rl_walking_policy --event-handlers console_direct+`: six passed; `colcon test-result --verbose`: six tests, zero errors/failures/skips.
- Launch `--show-args` confirmed `empty.sdf` is the default world.

## Observed trial results

All listed gait trials used the existing OP3 in `empty.sdf`, baseline checkpoint and nominal 50 Hz policy loop. Different code stages are identified because the measured stand convergence gate was added after the first trials.

| Trial | Start gate | Command | Active result | Pose evidence / outcome |
|---|---|---:|---|---|
| Continuous run | Earlier startup behavior | `vx=0.20`, continuous | 34.98 s policy time (about 1750 steps), then fall guard stopped inference | Captured pose from sim 2.04–21.245 s shows +0.570 m x displacement; maximum tilt in captured interval 0.183 rad. Full pose capture ended before policy stop, so late trajectory is not fully available. |
| Finite run 1 | Earlier startup behavior | `vx=0.20`, 15 s | 751 policy steps completed; max tilt about 0.119 rad; cooldown completed | From sim 2.04–12.04 s, +0.460 m x; from 2.04–17.04 s, +0.718 m x. Upright after cooldown in this trial. |
| Finite run 2 | Earlier startup behavior | `vx=0.20`, 15 s | 751 steps completed; max tilt about 0.167 rad; fell during cooldown | From 2.04–12.04 s, +0.387 m x; later trajectory tilted and fell after active policy time. |
| Gated run | Measured convergence | `vx=0.20`, 15 s | Completed 15 s; max tilt about 0.172 rad | Start joint error 0.0005 rad, but heading accumulated about 1.1 rad; x displacement over the 10-second measured window was only about +0.031 m and y drift was +0.115 m. Not reliable straight-forward travel. |
| Latest gated run | Measured convergence | `vx=0.30`, 15 s requested | Fell at about 3.36 s active policy time | First-step joint error 0.0004 rad; tilt grew to about 0.554 rad in policy logs; pose showed yaw/lateral drift before fall. |

These runs show that the policy can drive gait-like motion and in some trials travel forward for more than 10 seconds. They do **not** show repeatable forward walking: the current gated runs demonstrate heading drift and early fall. These historical results prompted the gain and timing experiment below. No screenshots were captured.

## Current gain and timing experiment

ROS 2 Jazzy, Gazebo Sim 8.16.0, empty world, 1 ms physics, nominal 50 Hz inference. Each trial started with a new simulation. With the array command and gain 0.02, two of three timer-driven runs completed. With synchronized inputs at the same gain, one of three completed and yaw changed by 2.48 rad in that run. At 0.04 both trials that reached inference stopped on tilt. A third stopped before inference when the ROS clock had not yet started. Startup now waits for simulation time.

At gain 0.015 and with the quiet stand gate, three consecutive launches produced these active-window measurements. Minimum base height exceeded 0.245 m. All three completed cooldown, with 601 valid observations, zero observed joint limit violations, maximum sensor timestamp difference 1 ms and maximum policy interval 20 ms. The pose stream samples slightly inside the policy window (11.98–11.99 s).

| Run | Active time (s) | World Δx (m) | World Δy (m) | Mean vx (m/s) | Δyaw (rad) | Max tilt (rad) |
|---|---:|---:|---:|---:|---:|---:|
| 1 | 12 | 0.675 | −0.032 | 0.0563 | −0.297 | 0.075 |
| 2 | 12 | 0.668 | +0.018 | 0.0558 | +0.072 | 0.074 |
| 3 | 12 | 0.680 | −0.093 | 0.0568 | −0.082 | 0.066 |

A separate check transformed the four lower corners of each sole box into world coordinates. Counting a swing when all four corners cleared 2 mm and the opposite sole was within 1 mm of the plane gave 27, 26 and 25 alternating swings per foot. These estimates use geometry rather than contact-force sensing.

Gain sensitivity was measurable with the world and policy held constant. Gazebo’s position controller drives the simulated joints differently from the force-limited MuJoCo actuator. The tested setting improves forward displacement and reduces tilt. These runs establish the initial walking milestone in this checkout. Speed tracking, heading accuracy, longer runs, field behavior and clean-clone source availability remain open. The staged-shoves variant was not evaluated.

The packaged launch was exercised three more times. The first waited for ROS simulation time until the 90 s wall-clock harness timeout. The two subsequent runs completed 12.00 s and cooldown with +0.688 and +0.707 m of forward travel, −0.086 and −0.029 m lateral travel, and peak tilt 0.076 and 0.071 rad. Both received 601 frames. Ctrl+C after cooldown ends the launch. The reason for intermittent clock delivery at startup remains unresolved.

Seven package tests passed, including synchronized controller timing. A separate comparison against the original humanoid-companion observation builder and actor over 128 seeded synthetic frames produced identical observation stacks and a maximum action error of zero. Only the GPU DevPod was exercised.

[All comparison trials](../architecture/rl-walking-evidence/trials.csv) and [sampled world trajectories for the five final walks](../architecture/rl-walking-evidence/trajectories.csv) are retained with this guide.

## Earlier Gazebo odometry experiment (superseded)

This earlier experiment used simulated odometry feedback. The
desired line passes through the base position at policy activation, along the
initial heading. A signed distance of 1 cm to the left produces a 0.02 m/s
rightward velocity request. A heading 0.05 rad left of the reference produces
a 0.10 rad/s rightward yaw request. Lateral speed saturates at ±0.10 m/s
and yaw rate at ±0.40 rad/s. The actor receives the corrections in its existing
joystick input. The forward request, joint mapping and checkpoint are unchanged.

Use `track_line:=false` on the same launch for comparison. The evaluator now
reports peak, RMS and final perpendicular distance to the line defined by the
first active ground-truth pose. Its sample time can differ slightly from the
odometry sample at activation. These measurements include normal gait sway.

### Straight-line tracking results

In empty.sdf at command 0.20 m/s and gain 0.015, all six 12 s comparison trials completed cooldown. Peak perpendicular error was 7.2–20.1 cm with tracking disabled and 3.2–4.3 cm with tracking enabled. A separate 30 s guided walk advanced 1.623 m with 4.0 cm peak error, 1.4 cm RMS error and 0.4 cm endpoint error. One earlier 30 s launch timed out before inference while waiting for ROS simulation time. Ten package tests passed.

[Trial metrics](../architecture/rl-walking-evidence/straight-line-trials.csv) · [Comparison plot](../architecture/rl-walking-evidence/straight-line-comparison.png)

## Current guidance using onboard IMU heading

The packaged policy now holds its initial heading using the orientation in the existing IMU message. Joint positions and IMU data are its only robot state inputs. The Gazebo odometry publisher, bridge and ROS odometry subscription were removed. The existing track_line argument selects the new heading correction. It cannot observe pure sideways slip or compensate for drifting IMU yaw.

Three forward trials completed 12.00–12.02 s and cooldown. Peak sideways deviation was 4.3–6.6 cm. A 30.02 s trial advanced 1.707 m, ended 3.5 cm from the starting line and had 9.1 cm peak deviation. Its net heading change was 0.36 degrees. These metrics come from an independent Gazebo pose recorder. All trials used empty.sdf, command 0.20 m/s, gain 0.015 and the baseline checkpoint. Thirteen tests passed and the installed Xacro expanded without an odometry publisher. Hardware operation remains unverified.

[Per-trial measurements](../architecture/rl-walking-evidence/imu-heading-trials.csv)
