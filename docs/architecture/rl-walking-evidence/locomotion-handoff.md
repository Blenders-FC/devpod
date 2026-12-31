# RL-SMOOTH-001 — Stand-to-policy handoff experiment

## Policy command contract

The checkpoint model card identifies MuJoCo Playground 0.2.0 `Op3Joystick` and publishes baseline forward tracking results in MuJoCo. The upstream sampler independently draws body-frame x in [−0.6, 1.5] m/s, body-frame y in [−0.8, 0.8] m/s and yaw in [−0.7, 0.7] rad/s, with a 10% chance of replacing the vector with all zeros. Commands refresh after step 500, about 10 s. This includes signed and mixed-axis vectors. Exact checkpoint sampler overrides and directional tracking statistics were unavailable. The published usable forward range was 0.3–0.8 m/s under the author's MuJoCo test criterion. Our 0.20 m/s reflects the project's demonstrated Gazebo operating point. [Sampler](https://github.com/google-deepmind/mujoco_playground/blob/v0.2.0/mujoco_playground/_src/locomotion/op3/joystick.py) · [Model card](https://huggingface.co/YauhenBichel/op3-humanoid-walking-ppo)

Both integrations use a 20 ms control period, three 49-element frames with local gyro, world-frame IMU up vector, command, joint offsets and delayed action, followed by checkpoint normalization and deterministic tanh actor inference. The 20 targets are stand angles plus 0.3 rad times the normalized actor outputs. Name-based mapping and the existing axis check are documented in the deployment guide. The upstream environment also adds observation noise during training. Gazebo's synchronized measured stack follows the deterministic companion inference. [Deployment guide](../rl-walking-policy.md)

## Reproducing the measurements

Use the display-backed GPU DevPod with ROS 2 Jazzy, Gazebo Sim 8.16.0, the existing baseline checkpoint and the workspace overlay. Run cases sequentially. The harness starts a fresh robot and empty world per case on an isolated local ROS domain and Gazebo partition, disables heading feedback for comparison, uses gain 0.015, and leaves the ball and RF bridge out of the trial. Output directories must be new.

```bash
cd /home/ws
source /opt/ros/jazzy/setup.bash
colcon build --packages-select rl_walking_policy
source install/setup.bash
trial_dir=$(mktemp -d /tmp/op3-locomotion.XXXXXX)
for case in forward backward left right ccw cw diagonal combined reversal; do
  python3 src/rl_walking_policy/tools/record_locomotion.py "$case" "$trial_dir/$case"
done
python3 src/rl_walking_policy/tools/measure_locomotion.py "$trial_dir"/* > "$trial_dir/metrics.json"
colcon test --packages-select rl_walking_policy
colcon test-result --test-result-base build/rl_walking_policy --verbose
```

The single-axis cases use the normal external receiver and neutral arming handshake, with ±0.20 m/s x, ±0.15 m/s y or ±0.40 rad/s yaw held for five simulated seconds. Reversal requests −0.20 m/s after five seconds of +0.20 m/s and stops at ten seconds. The actor's existing standalone fixed-command mode exercises diagonal (0.20, 0.15, 0) and combined (0.20, 0, 0.40). The external receiver continues to reject multi-axis requests. Both modes exercise their existing one-second cooldown. Heading hold is disabled for all trials to measure open-loop directional tracking.

Frames contain requested and actor-applied command vectors, paired sensor timestamps, joint positions and velocities in policy order, IMU orientation and angular velocity, raw normalized actor output, and the final published target vector in controller order. The Gazebo model pose is a separate evaluation stream. The evaluator differentiates position and unwrapped yaw on a 20 ms grid and rotates horizontal velocity into the robot's yaw-aligned frame. It computes joint acceleration from a centered 100 ms moving average of joint velocity followed by a centered difference. Gaps over 41 ms are excluded from interpolation and consecutive action differences require a 20 ms interval within 1 ms. The reported windows are the first 0.8 s, 2 to 5 s, the first 4 s after a reversal, the short reverse steady interval, and the first second of cooldown. A guard, completed cooldown and pre-inference timeout are distinct outcomes. Foot slip and contact force were not measured.

## Diagnosis and comparator

The first actuator request after quiet standing is the raw gait target. A step in requested joint position creates a velocity step in Gazebo's position tracking interface and can cause an abrupt initial weight transfer. The experiment interpolates from the checkpoint stand target to the current bounded actor target for 160 ms using smoothstep. The slope of the interpolation weight is zero at each endpoint and the target stays inside the original joint bounds. Inference remains active throughout and its action history records the original actions. During the blend, that history differs temporarily from actuation, and delayed initial foot loading can hurt responsiveness or move the gait into a less stable phase. This is a startup-only target blend.

Steady-state drift and weak velocity tracking can have separate causes. Gazebo uses a 1 ms physics step, a 500 Hz controller and a velocity-based position interface with gain 0.015. The Gazebo leg Xacros declare damping 0.1 and zero joint friction. The MuJoCo environment uses 4 ms physics and a force-limited position actuator with Kp 21.1, damping 1.084, armature 0.045 and a ±5 N·m force range in the reference MJCF. The gains are in different control laws. Differences in stance contact and actuator response are plausible contributors to sway, poor weight transfer and drift. The relative effects of these differences and the amount of foot slip remain unresolved. The Gazebo trials cover the selected operating points. [Jazzy controller position interface](https://control.ros.org/jazzy/doc/gz_ros2_control/doc/index.html#notes-on-the-command-interface)

The evaluator uses Gazebo pose solely to derive offline metrics. Future OP3 work still needs measured servo response, IMU orientation and time alignment, joint zero/sign calibration and independent hardware safety validation.

## Replaying the experimental build

The working tree uses the original stand-to-policy handoff. Apply the comparison patch in the nested policy checkout, build, then repeat the same case loop with the candidate parameter. Restore the original implementation afterward.

```bash
cd /home/ws
source /opt/ros/jazzy/setup.bash
comparison_patch="$PWD/docs/architecture/rl-walking-evidence/startup-blend.patch"
git -C src/rl_walking_policy apply "$comparison_patch"
colcon build --packages-select rl_walking_policy
source install/setup.bash
trial_dir=$(mktemp -d /tmp/op3-locomotion-blend.XXXXXX)
for case in forward backward left right ccw cw diagonal combined reversal; do
  python3 src/rl_walking_policy/tools/record_locomotion.py "$case" "$trial_dir/$case" \
    --ros-args -p startup_blend_seconds:=0.16
done
python3 src/rl_walking_policy/tools/measure_locomotion.py "$trial_dir"/* > "$trial_dir/metrics.json"
git -C src/rl_walking_policy apply --reverse "$comparison_patch"
colcon build --packages-select rl_walking_policy
```

Retry a pre-inference failure in a fresh output directory and keep the failed attempt as a separate entry. A fault during walking or cooldown belongs to the locomotion attempt.

## Result

**Reverted the blend.** The first actuator step fell from 0.085–0.144 rad at baseline to zero in the eight matched cases. Forward startup acceleration and gyro improved while early measured forward speed dropped from 0.077 to 0.020 m/s. Diagonal steady yaw went from −0.037 to +0.277 rad/s with zero yaw requested. Its yaw-rate RMSE rose from 0.196 to 0.359 rad/s, direction error from −4.0° to +18.2°, and consecutive action RMS variation from 0.111 to 0.280. Smoother initial targets therefore did not deliver acceptable directional behavior. The trial supports a startup discontinuity as a local contributor and leaves steady-state causes unresolved.

The table shows baseline → candidate, with one completed trial per measured case in each condition. Values for the reversal row refer to the initial forward segment. Baseline reached the full reverse actor request after about 4 s of slew and ended with mean body x velocity of −0.001 m/s. Both candidate reversal attempts faulted before inference, one on the synchronized-frame guard and one on stale IMU. The candidate forward trial also needed a fresh retry after stale IMU before inference.

| Case | Start joint acceleration RMS (rad/s²) | Start torso roll/pitch gyro RMS (rad/s) | Steady body vx, vy, yaw rate (m/s, m/s, rad/s) |
|---|---:|---:|---|
| forward | 3.63 → 0.49 | 0.22 → 0.08 | (+0.064, +0.018, -0.004) → (+0.051, -0.008, +0.010) |
| backward | 1.33 → 0.34 | 0.18 → 0.06 | (-0.035, +0.004, -0.072) → (-0.041, -0.004, -0.000) |
| left | 1.51 → 1.49 | 0.19 → 0.15 | (+0.004, +0.046, -0.086) → (+0.009, +0.043, -0.034) |
| right | 2.71 → 2.72 | 0.24 → 0.23 | (+0.007, -0.055, +0.006) → (-0.014, -0.043, -0.030) |
| ccw | 2.08 → 1.72 | 0.43 → 0.16 | (+0.008, -0.010, +0.411) → (-0.014, +0.008, +0.383) |
| cw | 2.65 → 1.91 | 0.47 → 0.40 | (+0.013, +0.003, -0.272) → (+0.003, +0.011, -0.368) |
| diagonal | 3.50 → 2.54 | 0.27 → 0.17 | (+0.071, +0.046, -0.037) → (+0.050, +0.072, +0.277) |
| combined | 3.82 → 2.78 | 0.32 → 0.17 | (+0.061, +0.002, +0.357) → (+0.057, +0.010, +0.446) |
| reversal | 3.17 → — | 0.25 → — | (+0.054, +0.008, -0.041) → — |

Nine baseline and eight candidate walks reached inference and completed cooldown without a fall during the observed trial window. Baseline had three additional startup failures, including two Gazebo Transport discovery crashes. The candidate had three pre-inference guard failures. This sample establishes scenario outcomes only. All completed trials had a maximum inference interval of 20 ms, with paired sensor skew ≤3 ms. Raw logs remain in the trial directories named in the [complete metric ledger](locomotion-handoff-metrics.json).

The affected package rebuilt after restoring the node. Its 32 tests completed with zero errors, failures or skips. Both evaluator scripts passed Python compilation. The empty SDF passed schema validation.

**Next experiment:** compare measured target-to-joint response in Gazebo and the reference MuJoCo model under the same bounded actuator input. Measure response delay and amplitude before choosing any actuator change. This can separate actuator dynamics from learned gait behavior while retaining onboard-only policy inputs.
