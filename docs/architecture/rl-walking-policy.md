# Pretrained OP3 PPO walking policy deployment

The Gazebo adapter deploys an externally trained actor. Use this page for the checkpoint, compatibility mapping and first run. The [runbook](rl-walking-operations.md) owns lifecycle and troubleshooting.

[Package source walkthrough — follow one sensor frame through to the controller](../../src/rl_walking_policy/README.md)

[Operator and maintainer runbook](rl-walking-operations.md) · [Trial ledger, measurements and trajectory plot](rl-walking-evidence/README.md)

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

The policy converts three 49-value sensor/command frames into 20 joint targets. The [observation layout and equations](rl-walking-operations.md#runtime-contract) describe timing, units and preprocessing. The [theory guide](../theory/README.md#5-reinforcement-learning-and-inference) explains how inference relates to training.

## Empty-world physical setup

Initial policy work uses the existing `empty.sdf`, not a parallel world/model. It is configured with a 1 ms physics step, real-time factor 1, 1000 Hz update rate and gravity `0 0 -9.8`. The ground plane now has explicit `mu=mu2=1.5`, zero restitution and ODE contact values (`kp=100000`, `kd=100`, `max_vel=1`, `min_depth=0.001`) matching the OP3 foot contact settings.

The right ankle-roll Xacro had duplicate friction entries including `mu1=9000`; the duplicate high value was removed so its foot friction agrees with the left foot's 1.5 value. The general simulation uses a position proportional gain of 0.02. The PPO launch selects 0.015 for the tested policy. The field model also received explicit idealized ground contact settings for the earlier field evaluation, but it is not the current walking test world. These parameter adjustments reduce obvious surface/control confounds; they do not reproduce MuJoCo contact or prove that physical properties are no longer causal.

## Compatibility mapping

The configured Gazebo command order is the existing 20-joint OP3 controller order, mirrored in the RF bridge configuration. Runtime policy mapping uses checkpoint actuator names; it must remain name-based and validated. The policy's target units are radians and the existing controller accepts position targets. Do not assume equivalent signs, limits, default pose or actuator ordering solely from the OP3 name.

The observation builder uses the existing ROS joint-state and IMU signals. Joint positions and IMU angular rate are available as ROS message fields. The orientation feature is the IMU’s positive Z axis expressed in world coordinates (the third column of the IMU-to-world rotation). IMU frame conventions and Gazebo's dynamics are important residual risks because coordinate/sign errors or latency can strongly alter a feedback gait. The policy's three-frame temporal history helps expose motion trends and gives the actor limited velocity/context information; startup history initialization follows the reference implementation in code.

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

See the [runbook](rl-walking-operations.md#what-to-expect-after-launch) for phases, pairing tolerances and fault behavior. The [early trial report](../archive/rl-walking-policy.md#observed-trial-results) and [research index](../research/README.md) preserve the failed starts, drift and later IMU heading trials.
