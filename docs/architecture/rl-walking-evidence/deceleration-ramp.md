# RL-STOP-RAMP-006 — Controlled deceleration

A valid zero `Twist` latches a normal stop. The adapter ramps the last velocity vector actually applied to PPO down to zero in 0.50 simulated seconds by default, then enters the existing one-second joint-target cooldown. Fixed-command runs begin the ramp at the configured duration. With heading hold enabled, the ramp can take longer to respect the yaw acceleration limit. `stop_ramp_seconds:=0.0` selects the earlier immediate-cutoff behavior.

The sender renews the wall-clock lease with zero commands during braking. Movement requests wait for the next measured stand and neutral handshake. Invalid commands and lease expiry enter cooldown directly, and sensing and tilt guards retain precedence. The code uses the existing actor command and simulation clock.

## Reproduction

From the display-backed ROS Jazzy GPU DevPod with the baseline checkpoint and empty world available:

```bash
cd /home/ws
source /opt/ros/jazzy/setup.bash
colcon build --packages-select rl_walking_policy
source install/setup.bash
trials=$(mktemp -d /tmp/op3-stop-ramp.XXXXXX)
for case in forward backward left right ccw cw diagonal combined; do
  python3 src/rl_walking_policy/tools/record_locomotion.py "$case" "$trials/$case" \
    --stop-observation 1.2
done
for mode in controlled interrupt invalid; do
  python3 src/rl_walking_policy/tools/record_locomotion.py forward "$trials/guided-$mode" \
    --stop-observation 1.2 --stop-mode "$mode" --ros-args -p track_line:=true
done
python3 src/rl_walking_policy/tools/measure_locomotion.py "$trials"/*/ > "$trials/metrics.json"
colcon test --packages-select rl_walking_policy
colcon test-result --test-result-base build/rl_walking_policy --verbose
```

The interrupt fixture sends one valid zero and then stops publishing. The invalid fixture sends a `Twist` with a nonzero unused axis. The measurements report simulated deceleration and cutoff times, actor commands, and motion in a common 1.2 s window starting at braking or immediate cutoff.

## Observed results

All eight direction cases and the guided forward control reached an exactly zero actor command after 0.50 simulated seconds and completed cooldown. The interrupted run cut the ramp short after 0.36 simulated seconds, with the last actor x command still +0.064 m/s. The invalid request entered cooldown on the next accepted frame, 0.014 simulated seconds after publication. None of the completed trials emitted actor output after cutoff. One extra interrupted attempt stopped at the sensor synchronization guard before walking and is retained in the ledger.

In single guided-forward trials, peak torso tilt over a 1.2 s stop response window measured 0.161 rad with the previous immediate cutoff and 0.053 rad with the ramp. Stop phase varies across launches, so this comparison does not establish a fall rate. All tests used simulation.

The package built and passed 41 tests with zero errors, failures or skips. Both evaluation scripts compiled. [All attempt records and raw data paths](deceleration-ramp-metrics.json)
