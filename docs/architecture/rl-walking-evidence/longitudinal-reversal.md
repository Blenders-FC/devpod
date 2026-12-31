# RL-REVERSAL-002 — Longitudinal reversal rate

The accepted [RL-SMOOTH-001 baseline](locomotion-handoff.md) reached the full −0.20 m/s actor request about four seconds after switching from +0.20 m/s. The body moved at about −0.001 m/s in the final second. Fresh controls held the new request for eight seconds to check whether more time at the endpoint restored walking. Standalone reverse and the published training envelope had already been assessed in the earlier trial.

The existing 0.10 m/s² slew leaves the actor below the external receiver's minimum nonzero longitudinal request magnitude of 0.15 m/s for about three seconds. The candidate uses 0.30 m/s² for this sign-changing transition, limiting the change to 0.006 m/s per 20 ms frame, keeping a zero crossing and returning to the ordinary slew at the target. The change applies only to externally commanded forward/backward sign changes. The rationale is to shorten the time spent near neutral, where the gait can settle. The higher input slew can change the gait phase at the eventual stop, so the cooldown outcome is part of the acceptance check.

## Reproduction

Use the display-backed Jazzy GPU DevPod and the baseline checkpoint. Each command starts a fresh empty world with the existing recorder, position gain 0.015 and heading correction disabled. The default five-second post-switch hold remains available for reproducing RL-SMOOTH-001.

```bash
cd /home/ws
source /opt/ros/jazzy/setup.bash
colcon build --packages-select rl_walking_policy
source install/setup.bash
base=$(mktemp -d /tmp/op3-reversal-base.XXXXXX)
for case in reversal reverse_to_forward; do
  python3 src/rl_walking_policy/tools/record_locomotion.py "$case" "$base/$case" --reversal-hold 8
done
python3 src/rl_walking_policy/tools/measure_locomotion.py "$base"/* > "$base/metrics.json"

patch_file="$PWD/docs/architecture/rl-walking-evidence/longitudinal-reversal.patch"
git -C src/rl_walking_policy apply "$patch_file"
colcon build --packages-select rl_walking_policy
source install/setup.bash
candidate=$(mktemp -d /tmp/op3-reversal-test.XXXXXX)
for case in reversal reverse_to_forward forward backward left right ccw cw diagonal combined; do
  python3 src/rl_walking_policy/tools/record_locomotion.py "$case" "$candidate/$case" \
    --reversal-hold 8 --ros-args -p longitudinal_reversal_rate:=0.30
done
python3 src/rl_walking_policy/tools/measure_locomotion.py "$candidate"/* > "$candidate/metrics.json"
git -C src/rl_walking_policy apply --reverse "$patch_file"
colcon build --packages-select rl_walking_policy
```

Retry pre-inference failures in fresh output directories and record them separately. Keep walking and cooldown faults in the comparison. The reversal fixture sends the initial request for five seconds and the opposite request for eight seconds. The two mixed-axis cases use fixed commands as in the accepted baseline. The existing evaluator reports separate startup, steady motion, reversal and cooldown windows. Reversal command latency ends when the actor input reaches 0.199 m/s in the new direction. Measured body response requires a trailing 0.8 s mean of at least 0.02 m/s in the new direction, using the yaw-aligned model pose stream and only samples after the actor changes sign. A blank response indicates the trial ended before the threshold was observed.

## Reversal outcome

**Rejected and reverted.** Both fresh baseline controls completed cooldown. One additional forward-to-reverse control tripped the synchronized-frame guard before inference. Both candidate trials reached the commanded active duration, but the reverse-to-forward candidate stopped on the tilt guard at 0.562 rad about 0.78 s into cooldown. The forward-to-reverse candidate completed cooldown.

| Transition | Time to full actor request, baseline → candidate | Measured response latency, baseline → candidate | Mean body x velocity in the final four seconds, baseline → candidate |
|---|---:|---:|---:|
| Forward to reverse | 4.00 → 1.34 s | Threshold absent → 1.50 s | −0.0002 → −0.030 m/s |
| Reverse to forward | 4.00 → 1.34 s | 5.32 → 2.66 s | +0.048 → +0.050 m/s |

In the forward-to-reverse trial, horizontal velocity RMSE during the final four seconds decreased from 0.200 to 0.182 m/s. The faster rate restored measured reverse motion without reaching the requested speed. In the opposite trial, the mean forward body velocity during the recorded cooldown interval was +0.161 m/s until the fault, compared with −0.019 m/s over the completed baseline cooldown. The intervals have different lengths. The stop remained phase-sensitive. Whether the altered gait phase caused the failure remains unresolved. The observed stop outcome is sufficient to reject the candidate against the original controller.

## Directional checks

The comparison uses the preserved RL-SMOOTH-001 baseline and the same five-second command schedules for the eight non-reversal cases. Reported vectors are yaw-aligned body vx and vy in m/s and yaw rate in rad/s. Single trials can vary even when the actor input is identical.
| Command | Baseline steady body vx, vy, yaw rate | Candidate steady body vx, vy, yaw rate | Candidate outcome |
|---|---|---|---|
| forward | (+0.064, +0.018, -0.004) | (+0.055, +0.011, -0.021) | completed |
| backward | (-0.035, +0.004, -0.072) | (-0.048, +0.001, -0.008) | completed |
| left | (+0.004, +0.046, -0.086) | (+0.017, +0.035, -0.103) | completed |
| right | (+0.007, -0.055, +0.006) | (-0.004, -0.037, -0.045) | completed |
| ccw | (+0.008, -0.010, +0.411) | (-0.004, +0.012, +0.227) | completed |
| cw | (+0.013, +0.003, -0.272) | (+0.008, +0.024, -0.388) | completed |
| diagonal | (+0.071, +0.046, -0.037) | (+0.076, +0.051, -0.031) | completed |
| combined | (+0.061, +0.002, +0.357) | (+0.060, -0.012, +0.380) | completed |

All eight directional checks completed cooldown and retained the intended direction. The worst steady actor-input difference from the requested components was 6 × 10⁻⁹ in the corresponding command units. The biggest observed directional difference was counterclockwise yaw (+0.411 → +0.227 rad/s). The one-trial samples and identical command path leave its attribution unresolved. The combined-motion case needed a fresh launch after a Gazebo Transport discovery crash before inference. See the [metric ledger](longitudinal-reversal-metrics.json) for all attempts and recording paths.

The candidate package built and passed 34 tests, including both signed rate-limiter cases. The accepted source and installed node were restored and the package rebuilt. The restored package passed 32 tests with zero failures, errors or skips. Both evaluator scripts compiled. The existing launch edits were preserved.

The next unresolved control question is how cooldown outcome depends on the gait state at the stop request. The recorded joint, IMU and pose traces support a phase-stratified stop comparison. Matched Gazebo/MuJoCo actuator-response work remains open. All trials in this cycle used simulation.
