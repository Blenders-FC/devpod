# RL-COOLDOWN-003 — Stop state and stand ramp duration

The accepted controller freezes the last position target at gait cutoff and interpolates to the checkpoint stand pose over one second. In the prior reverse-to-forward fault trace, torso tilt rose from 0.036 rad at cutoff to 0.181 rad after 0.20 s and 0.281 rad after 0.40 s. The tilt guard fired at 0.562 rad, 0.78 s into the ramp. The front-to-back balance problem developed while the controller was still returning toward stand. [Prior reversal results](longitudinal-reversal.md)

The comparison halves the linear ramp to 0.50 s to reach the symmetric stand request earlier. The rate of change of every joint target doubles for the same starting offset. This can restore a more symmetric posture sooner or increase the disturbance if the robot is still transferring weight. Gait inference stops on the same frame as before and the same tilt, sensor and command expiry guards remain active. The control change uses joint targets and simulation time. Gazebo pose is used offline for measurements.

The fresh controls stop the same +0.20 m/s forward gait after requesting cutoff at 5.00, 5.12 and 5.24 s of simulated walking. They also run a clockwise control at 5.00 s. The signed sum of the two knee angles is the left-minus-right flexion difference because the joint axes are opposite. The corresponding velocity sum distinguishes configurations that have similar angles while moving differently. These are measured state proxies. Support foot, contact load and phase causality remain unresolved. The 1.2 s observation window catches motion or guards after the shorter interpolation ends.

## Running the comparison

Use the display-backed ROS 2 Jazzy GPU DevPod, Gazebo Sim 8.16.0, the existing empty world and baseline checkpoint. Each invocation starts a fresh robot, uses position gain 0.015, and disables heading correction for comparison with the accepted directional matrix. Output directories must be new.

```bash
cd /home/ws
source /opt/ros/jazzy/setup.bash
colcon build --packages-select rl_walking_policy
source install/setup.bash

controls=$(mktemp -d /tmp/op3-cooldown-control.XXXXXX)
for entry in forward:5.00 forward:5.12 forward:5.24 cw:5.00; do
  case_name=${entry%:*}
  stop_at=${entry#*:}
  python3 src/rl_walking_policy/tools/record_locomotion.py "$case_name" "$controls/$entry" \
    --walk-seconds "$stop_at" --stop-observation 1.2
done
python3 src/rl_walking_policy/tools/measure_locomotion.py "$controls"/* > "$controls/metrics.json"

patch_file="$PWD/docs/architecture/rl-walking-evidence/cooldown-duration.patch"
git -C src/rl_walking_policy apply "$patch_file"
colcon build --packages-select rl_walking_policy
source install/setup.bash
candidate=$(mktemp -d /tmp/op3-cooldown-test.XXXXXX)
for entry in forward:5.00 forward:5.12 forward:5.24 cw:5.00 reverse_to_forward:5.00 \
             reversal:5.00 backward:5.00 left:5.00 right:5.00 ccw:5.00 diagonal:5.00 combined:5.00; do
  case_name=${entry%:*}
  stop_at=${entry#*:}
  python3 src/rl_walking_policy/tools/record_locomotion.py "$case_name" "$candidate/$entry" \
    --walk-seconds "$stop_at" --reversal-hold 8 --stop-observation 1.2 \
    --ros-args -p cooldown_seconds:=0.50
done
python3 src/rl_walking_policy/tools/measure_locomotion.py "$candidate"/* > "$candidate/metrics.json"
git -C src/rl_walking_policy apply --reverse "$patch_file"
colcon build --packages-select rl_walking_policy
```

Retry a launch that fails before inference in a fresh output directory. Preserve all fault outcomes after gait activation and cooldown completion. Request times are quantized by the ROS command publish interval and accepted sensor stamps. The metrics ledger retains the actual cutoff times and measured knee states.

## Decision

**Reverted the 0.50 s ramp.** Across four fresh stop schedules, median horizontal speed RMS rose from 0.080 to 0.134 m/s and median roll/pitch gyro RMS rose from 0.239 to 0.396 rad/s. Both metrics increased in every fresh comparison. The later forward stop reached a lower peak tilt with the shorter ramp, but the knees were moving in opposite relative directions at cutoff in the two runs. The shorter ramp reached the stand request in 0.50–0.52 s. Measured body and torso motion increased despite the earlier stand request.

The table shows one-second control → half-second candidate. The knee measurements describe the observed stop state at the paired sample nearest cutoff. These schedules sampled distinct states, with one run per schedule and condition.

| Request | Knee flexion difference (rad) | Knee flexion rate difference (rad/s) | Peak torso tilt (rad) | Torso roll/pitch gyro RMS (rad/s) | Horizontal speed RMS (m/s) | Joint acceleration RMS (rad/s²) |
|---|---:|---:|---:|---:|---:|---:|
| forward at 5.00 s | 0.049 → 0.012 | -0.864 → -1.518 | 0.070 → 0.095 | 0.208 → 0.423 | 0.071 → 0.143 | 0.557 → 0.748 |
| forward at 5.12 s | 0.039 → 0.046 | -0.758 → -1.095 | 0.061 → 0.075 | 0.269 → 0.369 | 0.090 → 0.126 | 0.378 → 0.623 |
| forward at 5.24 s | -0.084 → -0.067 | -0.470 → 0.487 | 0.170 → 0.078 | 0.307 → 0.328 | 0.096 → 0.103 | 0.746 → 0.603 |
| cw at 5.00 s | 0.098 → -0.018 | -0.065 → -1.300 | 0.084 → 0.097 | 0.178 → 0.430 | 0.060 → 0.144 | 0.623 → 0.625 |

## Directional checks

| Case | Accepted baseline steady body vx, vy, yaw rate | Candidate steady body vx, vy, yaw rate | Candidate outcome |
|---|---|---|---|
| forward | (+0.064, +0.018, -0.004) | (+0.054, +0.003, +0.024) | completed |
| backward | (-0.035, +0.004, -0.072) | (-0.051, -0.001, -0.021) | completed |
| left | (+0.004, +0.046, -0.086) | (+0.005, +0.031, -0.063) | completed |
| right | (+0.007, -0.055, +0.006) | (+0.009, -0.045, -0.019) | completed |
| ccw | (+0.008, -0.010, +0.411) | (-0.022, +0.003, +0.304) | completed |
| cw | (+0.013, +0.003, -0.272) | (+0.011, +0.016, -0.386) | completed |
| diagonal | (+0.071, +0.046, -0.037) | (+0.069, +0.049, -0.075) | completed |
| combined | (+0.061, +0.002, +0.357) | (+0.061, -0.003, +0.335) | completed |

All four fresh controls and twelve candidate trials completed the observation window, including the eight directional cases and both long reversal cases with the accepted reversal rate. All completed runs retained 20 ms maximum policy intervals and produced zero policy outputs after cutoff. The directional table reports body vx and vy in m/s and yaw rate in rad/s. Its accepted reference uses the prior five-second matrix. The visible tracking differences are single-trial variation under identical pre-stop controller logic. Both shorter-ramp reversal trials completed under the accepted reversal rate. The original fault occurred with the rejected faster reversal and remains unresolved. [Complete metric ledger and recording paths](cooldown-stability-metrics.json)

The candidate package built and passed 33 tests. The accepted controller and its tests were restored, rebuilt, and passed 32 tests with zero failures, errors or skips. The installed node matched the restored source. Both evaluator scripts compiled. All runs were simulation-only.

The next stopping experiment should compare at measured support states with repeated trials. Foot contact can label those states offline in Gazebo. An onboard-only proxy would need to predict them before it could drive a phase-aware transition.
