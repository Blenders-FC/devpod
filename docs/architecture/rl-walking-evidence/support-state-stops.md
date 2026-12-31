# RL-SUPPORT-004 — Contact-labeled stops

The previous cooldown comparison found different knee configurations at identical requested stop times. This experiment measures ground contact at the actual stop and compares stops within those labels. It uses the accepted +0.20 m/s forward request, the original one-second cooldown, an empty world, and a 1.2 s observation window after cutoff. [Previous comparison](cooldown-stability.md)

## Measurement and fixture

The recorder adds one contact sensor to the ground collision in a trial-local copy of the empty world. Each contact message supplies simultaneous contact pairs from the same Gazebo step. The label is left, right, double, or other OP3 ground contact. A missing sample within 5 ms of the requested timestamp is unknown. These labels describe geometric contact. Load distribution remains unmeasured. The topic stays in Gazebo Transport and the production controller consumes its existing ROS interfaces. [Gazebo contact sensor documentation](https://gazebosim.org/docs/harmonic/sensors/#contact-sensor) · [Harmonic contact system implementation](https://github.com/gazebosim/gz-sim/blob/gz-sim8/src/systems/contact/Contact.cc)

The timed control sends zero after five seconds. A support-targeted fixture starts looking after five seconds and sends zero on its regular external command interface on the first requested contact label, or at the two-second deadline. The actor and watchdog use their normal paths. The evaluator re-labels the actual cutoff independently from the recorded contact timestamps. A request/cutoff mismatch stays in the ledger rather than entering the corresponding matched cohort. Stop delay is measured from the nominal five-second point to cutoff.

As an offline check for a future onboard proxy, the evaluator compares the sign of left-minus-right knee flexion with the actual single-contact side after two seconds of walking. This predicts the less-flexed knee as the contacting one. It is a forward-gait sanity check. Double support and unknown contact frames are counted separately, and consecutive actor frames are correlated.

## Reproduction

Run sequentially in the display-backed GPU DevPod with ROS Jazzy, Gazebo Sim 8.16.0 and the existing checkpoint and install overlay. Use new trial directories.

```bash
cd /home/ws
source /opt/ros/jazzy/setup.bash
source install/setup.bash
trials=$(mktemp -d /tmp/op3-support.XXXXXX)
for attempt in 1 2 3; do
  python3 src/rl_walking_policy/tools/record_locomotion.py forward "$trials/timed-$attempt" \
    --walk-seconds 5 --stop-observation 1.2 --record-support --ros-args -p stop_ramp_seconds:=0.0
  for support in left right double; do
    python3 src/rl_walking_policy/tools/record_locomotion.py forward "$trials/$support-$attempt" \
      --walk-seconds 5 --stop-observation 1.2 --stop-support "$support" --ros-args -p stop_ramp_seconds:=0.0
  done
done
python3 src/rl_walking_policy/tools/measure_locomotion.py "$trials"/* > "$trials/metrics.json"
python3 src/rl_walking_policy/tools/measure_locomotion.py --support-summary \
  "$trials"/*/ > "$trials/summary.json"
gz sdf -k "$trials/timed-1/contact_world.sdf"
```

Record startup failures and retry them in new directories. Use `measured_stop_support`, `requested_stop_support`, `stop_trigger`, and `status` to select matched runs. Use the full set of completed runs when calculating contact coverage and proxy agreement. The trial ledger lists the paths used for this task.

## Results

Of 19 comparison starts, 15 ran through the 1.2 s observation window. Four stopped on existing sensor/clock guards before inference. Three timed controls, three left-target runs and three right-target runs qualified for their cohorts. One right-target run cut off in left contact. All five double-target runs completed in single contact at cutoff. The setup run, also unmatched, is recorded separately.

| Fixture cohort | Trials | Median stop delay (s) | Median peak torso tilt (rad) | Median torso roll/pitch gyro RMS (rad/s) | Median horizontal speed RMS (m/s) |
|---|---:|---:|---:|---:|---:|
| timed | 3 | 0.020 | 0.132 | 0.369 | 0.131 |
| left | 3 | 0.040 | 0.171 | 0.410 | 0.140 |
| right | 3 | 0.020 | 0.116 | 0.371 | 0.126 |
| double | 0 | — | — | — | — |

The left and right cohorts come from the same forward command and cooldown duration. The right cohort had lower median peak tilt (0.116 vs 0.171 rad) with three runs per cohort. The timed cohort contained two measured left-contact stops and one right-contact stop. Small samples, unequal natural gait states within each contact class, and variation in request-to-cutoff timing limit the comparison.

Across completed comparison runs, steady walking had 1,185 left, 1,052 right, 15 double and 63 unknown actor-frame labels. The longest sampled consecutive double-contact interval was 13 ms. Recorded zero-command send-to-cutoff delays ranged from 3 to 20 ms, consistent with the lack of matched double-contact stops. All completed runs kept the 20 ms maximum actor interval and emitted zero policy outputs after gait cutoff.

The less-flexed-knee rule agreed with contact on 2,097 of 2,237 labeled single-contact frames (93.7%). It agreed at actual cutoff in 14 of 15 completed trials. This scoring excludes double and unknown frames and covers one gait command with correlated samples. It supports further evaluation of the proxy and provides no measurement of double-contact prediction.

The instrumented SDF passed validation. Removing its single ground contact sensor produced the same canonical XML as the installed empty world. Same-step contact labeling and stale-sample checks passed, all three evaluation scripts compiled, and `rl_walking_policy` built and passed 32 package tests. [Metric ledger with all attempts and raw paths](support-state-stops-metrics.json)

An uninstrumented diagonal smoke run tripped the existing tilt guard at 0.587 rad during active gait, before scheduled cutoff. A fresh run completed its five-second walk and normal cooldown. Both used the stock world. Logs are in `/tmp/op3-su4-normal` and `/tmp/op3-su4-normal-retry`. These separate runs are excluded from the forward support cohorts.
