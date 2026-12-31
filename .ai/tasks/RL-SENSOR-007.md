# RL-SENSOR-007 — Explain walking-policy stale IMU fault

Last updated: 2026-12-28 UTC.

Status: Completed. Interpreted the supplied log and verified the fault handling in the checked-out source.

The node computes sample age as ROS simulation time minus the sample header timestamp. At 20.743 s, the IMU was 0.183 s old, which exceeded the 0.120 s limit by 0.063 s. The joint-state timestamp was 0.023 s ahead of the node clock, within the 0.050 s future tolerance. The fault path cancels the timer and shuts down the policy process. See `src/rl_walking_policy/rl_walking_policy/node.py` and `docs/architecture/rl-walking-operations.md`.

Inspected Git status, handoff state, source and relevant documentation using git status, rg, cat and sed. The default shell sandbox failed at bwrap loopback setup, and escalated reads succeeded. No runtime tests were run for this explanation.

Modified only this task record and `.ai/CURRENT_TASK.md`. The cause of delayed or stale-stamped IMU delivery remains unverified. If it recurs, compare `/robotis_op3/imu` header timestamps with `/clock` before restarting the walking policy.

## Timing-flow follow-up

Completed 2026-12-28. Traced the configured Gazebo clock, joint state, and 50 Hz IMU streams through the bridge and inspected the installed Jazzy rclpy clock callback. It updates the node clock from the last processed clock message. Separate topic delivery can explain a sample timestamp ahead of that clock. Sensor ages are calculated from headers. The latest pair must be within 5 ms, and ROS time must reach the IMU stamp within 1 microsecond. The expected actor period is 20 ms for the baseline. The timer and both sensor callbacks share the same tick path, with no repeated inference for the same IMU stamp. Accepted IMU time drives motion phases, while the external command lease uses monotonic real time. The packaged output goes directly to the position controller.

Verified by source and installed-library inspection using rg, nl, Python inspection and gz sim --versions. Local tools reported ROS Jazzy and Gazebo Sim 8.16.0. No simulation was launched and no runtime tests were run. The delivery cause of the original stale sample remains unresolved. No project priority changed. Updated this record and the current-task summary only.

## Live investigation

In progress on 2026-12-28. Found the exact incident in `~/.ros/log/python3_1577666_1798487085045.log`. It occurred in READY, before walking inference, on the soccer field launch. The original logs retained one fault snapshot and no per-frame timestamps.

Reproduced the stale IMU fault on a disposable field launch in isolated ROS domain 183 and Gazebo partition `op3_imu_capture_183`. The first policy session reached READY with a 25 ms peak IMU age and 20 ms stamp intervals for both native Gazebo messages and policy IMU callbacks. In the second session, at the reproduced fault, the policy clock was 42.250 s, the joint state was stamped 42.268 s, and the last processed IMU sample was stamped 42.120 s. There was a 350.7 ms monotonic gap between the last two policy IMU callbacks. Over that gap, native Gazebo IMU delivery continued at 20 ms stamp intervals through 42.420 s. This establishes a transient interruption and catch-up on the ROS or policy-consumption path for the reproduced fault, rather than a steady stream of 130 ms-old IMU samples or a stopped Gazebo IMU. Which software layer caused the stall is unverified. An independent ROS subscriber capture is in progress.

The follow-up field launch used isolated domain 184 and an independent ROS process subscribed to `/clock` and `/robotis_op3/imu` with best-effort depth-one subscriptions. At a reproduced 336.8 ms gap between policy IMU callbacks, the independent subscriber received 18 IMU messages stamped 42.080 through 42.420 s. Its maximum IMU callback interval around the gap was 20.5 ms, and its maximum clock interval was 1.5 ms. The policy's shared tick path also paused for most of the gap. The policy resumed with skewed inputs and shut down on the separate future-joint guard at 42.319 s, with the joint state 99 ms ahead and IMU 99 ms behind. The independent stream stayed healthy during this occurrence. The evidence localizes the interruption to policy-process callback handling or its individual subscriptions. It does not distinguish scheduling, executor behavior, or delivery to the individual subscriber.

Commands and verification: inspected incident logs using rg and cat; used sourced Jazzy and `ros2 launch op3_gazebo_ros2 robot_sim.launch.py use_rf_bridge:=false` under isolated domains, instrumented the unchanged policy in a temporary subclass, and inspected native and ROS traces with Python. The first run wrapper attempt failed due to shell nounset during ROS setup and was corrected. Captures and temporary probes are under `/tmp/op3-imu-investigation/`. No production source, configuration, or thresholds were modified. The exact historical stall remains unproven because that run did not retain per-frame timestamps. Next diagnostic if deeper attribution is needed: correlate policy process scheduling and ROS subscription/executor callback timing during the interruption.

Status: Completed for classifying the reproduced delay. Two additional follow-up READY sessions ran without either timing fault during their capture windows and peaked at 24 and 33 ms IMU age. Both isolated wrappers exited zero with clean Gazebo shutdown. Production timing behavior was observed without patching production files. Modified handoff files are this record, `.ai/CURRENT_TASK.md`, and `.ai/PROGRESS.md`.

Observation follow-up, 2026-12-28: verified with observation.py and a read of the baseline NPZ that each accepted update contributes one IMU reading to a three-frame input history. There are six IMU-derived values per frame (angular velocity and orientation-derived up vector), 18 IMU-derived values in the 147-value actor input, and zero padding until the initial history fills. No runtime experiment or production changes for this clarification.
