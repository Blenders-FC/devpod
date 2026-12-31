# OP3 empty-world experiment record

On 23 December 2026 the baseline PPO actor drove the existing Gazebo OP3 forward for 12 simulated seconds on five occasions at the final operating point. Five of six launches across the last two series reached inference. Each of those five advanced at least 0.668 m and completed cooldown. One launch spent the 90-second wall-time observation window waiting for simulation time. Count that attempt when evaluating startup reliability.

![World trajectories for the five completed walks, plotted relative to each starting position](forward-paths.png)

## Trial ledger

All six series below used the same baseline checkpoint, empty world, 0.20 m/s forward command, zero lateral and yaw commands, and a requested duration of 12 s. Each row covers three fresh launches. Changes accumulated down the table. Earlier trials in the deployment guide include different durations, surfaces, commands and startup behavior.

| Series in trials.csv | What changed | What happened |
|---|---|---|
| op3-atomic-series1 | One array per policy step, existing position controller, gain 0.02 | Two completed with 0.401 and 0.427 m forward displacement. Both turned. Third tripped the tilt guard. |
| op3-atomic-sync1 | Step on a new 50 Hz IMU sample paired with measured joint angles | Two tilt stops. The completed trial moved 0.178 m forward and 0.676 m sideways, with 2.48 rad of heading change. |
| op3-atomic-sync004 | Increased position gain to 0.04 | Two tilt stops. A third launch received sensor stamps before a usable ROS clock. |
| op3-atomic-sync0015 | Reduced position gain to 0.015 | Two completed and advanced 0.732 and 0.736 m. One recorded a 40 ms gap between policy inputs. One launch stopped before inference on the clock check. |
| op3-quiet0015 | Wait for simulation time at startup and require low tilt and gyro magnitude while settling | Three completed and advanced 0.668–0.680 m. Each reached standby after cooldown. |
| op3-final-launch | Packaged the tested gain as the policy launch default | One startup timeout followed by two completed walks of 0.688 and 0.707 m. |

Gain sensitivity persisted after the actuator ordering, observation layout and initial pose had been checked. Sending all joints together removed a source of ambiguity in command delivery. Synchronizing sensors made the age of each pair measurable. Neither change alone yielded consistent forward travel at 0.02. Reducing the gain improved performance in these samples. No trial measured motor torque, end-to-end actuation delay or contact forces, so the results cannot distinguish every cause of the earlier falls.

## Measurements and interpretation

- **Active duration** starts at the logged transition to PPO inference. At 50 Hz, samples at both endpoints of a 12-second interval give 601 steps. Startup, standing and the one-second return to default pose are outside this interval.
- **World displacement** is the final minus initial Gazebo model position within the active interval. The robot spawned facing world +X. Mean forward speed divides world Δx by the elapsed time between the actual pose samples. Δy and net yaw change describe path drift. Net yaw uses the wrapped difference between endpoint headings.
- **Tilt** is the angle between the IMU positive z-axis and world vertical. The node tracks its maximum from startup. The tilt guard interrupts output above 0.55 rad. A tilt stop reports the threshold crossing, independently of whether the robot has already hit the floor.
- **Foot clearance** was estimated from the model and ankle poses by transforming the four bottom corners of each collision box into world coordinates. A foot counted as swinging when its lowest corner cleared 2 mm while the opposite sole was within 1 mm of the plane. Successive samples of the same swing counted once. The three quiet-start trials gave 27, 26 and 25 alternating swings per foot. This geometric measure complements base displacement and has no force information.
- **Timing and validity** refer to the sensor messages observed by the node. The last five completed trials each had 601 accepted frames, maximum pair skew of 1 ms and maximum inter-frame gap of 20 ms. The finite-value and measured-position guards remained clear. These checks do not measure between-sample excursions.
- **Command tracking** remains limited. The five runs averaged 0.056–0.059 m/s forward, about 28–30% of the request. Final lateral displacement ranged from −0.093 to +0.018 m. Long-duration stability, higher speeds, field surfaces and the no-GPU environment need separate evidence.

## Evidence files

[trials.csv](trials.csv) holds all 18 attempts in this comparison. Empty duration or displacement fields mean no completed active-window metric was recorded. Blank skew and gap fields in the first series predate that instrumentation. Read the stop reason alongside the completion flag.

[trajectories.csv](trajectories.csv) retains world pose at roughly 10 Hz for the five completed walks in the final two series. Time is relative to policy activation. The plot subtracts each trace's first recorded position and uses equal axis scales. Use the full-rate capture for endpoint measurements. The archived trajectory omits individual joint, IMU and foot poses.

The [deployment guide](../rl-walking-policy.md) gives the capture command. The [trial summarizer](../../../src/rl_walking_policy/tools/summarize_trial.py) takes a launch log and Gazebo pose capture, matches the active interval, and checks endpoint coverage before estimating displacement. Raw captures originally lived under temporary directories named after the series. The CSVs preserve the measurements independently of the DevPod's temporary directory.

## Straight-line tracking comparison

In empty.sdf at command 0.20 m/s and gain 0.015, all six 12 s comparison trials completed cooldown. Peak perpendicular error was 7.2–20.1 cm with tracking disabled and 3.2–4.3 cm with tracking enabled. A separate 30 s guided walk advanced 1.623 m with 4.0 cm peak error, 1.4 cm RMS error and 0.4 cm endpoint error. One earlier 30 s launch timed out before inference while waiting for ROS simulation time. Ten package tests passed. See the [measurements](straight-line-trials.csv).

![Independent pose traces with tracking off and on](straight-line-comparison.png)

The odometry-based runs above are historical. The [onboard IMU heading trials](imu-heading-trials.csv) score the replacement controller using the same independent pose measurements.
