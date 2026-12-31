# Development Progress

## Completed

- **RL-WALK-001 policy deployment implemented and exercised in the existing GPU DevPod.** The baseline checkpoint is loaded by a NumPy inference adapter, the ROS 2 node builds observations and publishes position targets through the existing OP3 control architecture, and the policy launch defaults to the existing `empty.sdf` world. See [the task record](tasks/RL-WALK-001.md) and [deployment guide](../docs/architecture/rl-walking-policy.md).
- Source-level changes prepared the empty-world ground contact with explicit friction/contact values and removed a duplicate high friction entry from the right ankle-roll Xacro. A diagnostic Gazebo position proportional gain is set to `0.02`. These changes do not prove dynamic equivalence with MuJoCo.
- Added a measured stand-pose convergence gate and a timed smooth return-to-default-pose cooldown. The gate reduced initial measured joint error to about 0.0004–0.0005 rad in observed trials. Cooldown did not eliminate all post-walk falls.
- Built affected packages successfully: `op3_description`, `op3_gazebo_ros2`, and `rl_walking_policy`. `gz sdf -k` accepted the edited empty world. Policy test suite: six passed, zero errors/failures/skips.
- Observed forward locomotion in `empty.sdf`: one ungated continuous run executed for 34.98 seconds of policy time before the safety fall guard; an ungated 15-second run also completed. Pose traces show forward displacement. These are trial observations, not a stable deployment result.
- Later trials exposed unresolved instability: one 15-second run fell during cooldown; gated `vx=0.20` veered (yaw grew to about 1.1 rad); gated `vx=0.30` fell after about 3.36 seconds. Therefore repeatable straight 10-second walking is not yet established.

## Environment and repository facts

- The active environment is the GPU DevPod (user confirmed). Runtime ROS 2/Gazebo launch and build evidence was collected there.
- Ordinary managed command execution fails before command startup with `bwrap: loopback: Failed RTM_NEWADDR: Operation not permitted`; escalated execution was used. The exact outer sandbox configuration is not exposed.
- Root Git status contains pre-existing unrelated edits (`.devcontainer/devcontainer.json`, `.gitignore`, `repos.repos`) and untracked task/docs/source trees. Source repositories under `src/` have their own working changes; preserve all of them. Root `.gitignore` excludes source trees, limiting clean-clone reproducibility.

## Earlier project documentation and architecture

- Local skills and project guides are recorded under `.agents/skills` and `docs/`.
- Existing ROS 2 package, launch, world and control architecture inspection is documented in the relevant architecture guides.

## Current milestone status

RL-WALK-001 demonstrated repeatable 12 s forward locomotion in empty.sdf at position gain 0.015. Five walking trials completed cooldown, including two consecutive packaged launches, with one additional startup clock timeout. Seven package tests passed. See the permanent task record and deployment guide for all run outcomes.

The 2026-12-24 walking-policy handoff adds a maintainer runbook and an evidence index covering all 18 comparison attempts, including pre-inference timeouts. Historical simulation results retain their original scope.

2026-12-24 — Added the [package source walkthrough](../src/rl_walking_policy/README.md) covering entry points, timestamp pairing, inference, joint mapping, lifecycle, tests and pose analysis. Documentation only.

### Straight-line tracking results

In empty.sdf at command 0.20 m/s and gain 0.015, all six 12 s comparison trials completed cooldown. Peak perpendicular error was 7.2–20.1 cm with tracking disabled and 3.2–4.3 cm with tracking enabled. A separate 30 s guided walk advanced 1.623 m with 4.0 cm peak error, 1.4 cm RMS error and 0.4 cm endpoint error. One earlier 30 s launch timed out before inference while waiting for ROS simulation time. Ten package tests passed.

**Current guidance (2026-12-24):** IMU heading hold replaces Gazebo odometry feedback. Three 12 s runs and one 30 s run completed cooldown in simulation. See the [recorded measurements](../docs/architecture/rl-walking-evidence/imu-heading-trials.csv).

2026-12-26 — RL-TELEOP-001 added keyboard-controlled forward walking in the GPU DevPod. Speed changes, repeated starts, stop requests and source loss exercised in Gazebo. Twenty package tests passed. Autonomous post-change run completed 601 steps but fell during cooldown. The display-free EGL trial failed before activation. See docs/architecture/op3-keyboard.md.

RL-AXES-001 completed. Both signed lateral and yaw inputs verified in eight Gazebo walks. One additional launch faulted before READY. See the signed-axis trial ledger in docs/architecture/rl-walking-evidence/.

RL-REVERSE-001 verified negative linear.x through keyboard, validation, actor and Gazebo pose. Reverse speed tracking is weak at −0.15; a larger autonomous command moved substantially but fell in cooldown.
RL-REVERSE-001: keyboard reverse now uses −0.20 m/s; three short simulation trials verified travel and completed cooldown.

2026-12-27 — RL-SMOOTH-001 established a synchronized locomotion baseline for nine empty-world scenarios. The 160 ms candidate blend removed the first joint target step but worsened steady diagonal yaw and was reverted. The restored policy package passed 32 tests. Candidate reversal was blocked before inference by sensor guards. See [measurement results and reproduction commands](../docs/architecture/rl-walking-evidence/locomotion-handoff.md).

2026-12-27 — RL-REVERSAL-002 compared one longitudinal reversal rate against the accepted controller. Command reversal shortened from 4.00 to 1.34 s and forward-to-reverse regained sustained motion. A reverse-to-forward cooldown tilt guard led to restoring the baseline. Eight non-reversal directional checks completed, and the restored package passed 32 tests. [Results](../docs/architecture/rl-walking-evidence/longitudinal-reversal.md)

2026-12-27 — RL-COOLDOWN-003 replayed previous stop traces, measured cutoff state in fresh forward and clockwise trials, and compared a half-second ramp over a common observation horizon. The shorter ramp increased body and torso motion in every fresh comparison and was reverted. All eight directional checks and both accepted-rate reversals completed. The restored package passed 32 tests. [Results](../docs/architecture/rl-walking-evidence/cooldown-stability.md)

2026-12-27 — RL-SUPPORT-004 added opt-in Gazebo ground-contact labeling and completed three left-contact, three right-contact and three timed stops under the accepted cooldown. The double-target trials switched to single contact before actual cutoff. The forward single-contact knee proxy agreed on 93.7% of labeled actor frames. [Results](../docs/architecture/rl-walking-evidence/support-state-stops.md)

2026-12-28 — RL-RAMP-005 added a configurable 0.30 s startup velocity ramp and limited yaw steps when heading hold engages or releases. All eight directional checks and three final live/guided checks completed cooldown in simulation, and 36 package tests passed. [Metrics](../docs/architecture/rl-walking-evidence/startup-command-ramp-metrics.json)

2026-12-28 — RL-STOP-RAMP-006 added a configurable 0.50 s actor-command brake for normal stops, with existing immediate watchdog and invalid-command paths. Nine normal stops and both safety fixtures completed. The policy package passed 41 tests. [Results](../docs/architecture/rl-walking-evidence/deceleration-ramp.md)

2026-12-28 — GZ-UTILS-001 added six standalone ROS 2 field placement/reset services. Nine gtest cases and a complete isolated Gazebo 8.16.0 field run passed, including ten scene resets, the moving-ball reset and policy restart. The robot result certifies immediate base placement only. [Task and evidence](tasks/GZ-UTILS-001.md)

2026-12-28 — RL-SENSOR-007 reproduced a stale IMU fault in READY while Gazebo IMU output continued at 50 Hz. A follow-up captured a 337 ms gap in policy IMU callbacks during which an independent ROS subscriber continued receiving both IMU and clock messages. The policy-side interruption is verified for that run. Its exact cause and the original incident's per-frame timing remain unresolved. [Investigation](tasks/RL-SENSOR-007.md)

2026-12-29 — [RL-FIDELITY-008](../docs/architecture/rl-walking-evidence/gait-fidelity.md) verified identical actor replay over 277 saved frames and quantified target attenuation in a ball-free Gazebo run. Contact reconstruction suggests millimeter-scale clearance. Paired MuJoCo response and loaded slip remain unverified.

2026-12-29 — [RL-FIDELITY-009](../experiments/RL-FIDELITY-009/README.md) isolated actuator attenuation in matched native simulation. Gazebo retained 51.5% amplitude at 2 Hz versus 105.6–111.4% for MuJoCo. Both zero-gravity and gravity-loaded trials repeated exactly. No controller changes.

2026-12-29 — [RL-FIDELITY-010](../experiments/RL-FIDELITY-010/README.md) added the opt-in reference simulation backend. Fixed-base step, sweep, gravity, replay and saturation results met the provisional criteria. All 40 numerical checks passed. The original velocity servo remains default. No closed-loop gait or contact validation.

2026-12-30 — [RL-FIDELITY-011](../experiments/RL-FIDELITY-011/README.md) stopped at the free-base touchdown guard. First impact matched link-only momentum, bypassing intended rotor inertia. Closed-loop gait remains untested.

2026-12-30 — [MJ-PERF-001](../experiments/MJ-PERF-001/MJ-PERF-001.md) established a host native CPU baseline for one OP3. Native forward and turning matched the MJX-JAX reference on the measured locomotion outcomes. Headless NumPy walking achieved 161.70× real time. Full RGB returned 0.85× at 25 Hz and 1.62× at 12.5 Hz. The native baseline can be staged with MuJoCo core, NumPy and local assets.

2026-12-30 — [MJ-PACK-001](tasks/MJ-PACK-001.md) packaged the MJ-PERF-001 runtime with a pinned CPU wheelhouse and all required assets. A fresh offline install from the extracted archive completed the 100-cycle headless walk on the host.

2026-12-30 — [MJ-ENV-001B](../experiments/MJ-ENV-001/MJ-ENV-001.md) installed the native MuJoCo CPU runtime in DevPod. Forward and turn matched the host's native motion summaries exactly. All three policy trials finished without a fall. Headless walking reached 162.86×, 12.5 Hz software RGB reached 1.81× and the software viewer completed. ROS Jazzy message round-trips passed. The existing OpenCV binding requires the system NumPy 1.x environment, where CvBridge conversion passed.

2026-12-30 — [MJ-ROS-001](../experiments/MJ-ROS-001/MJ-ROS-001.md) added the native MuJoCo Twist adapter. Live input, watchdog, the existing keyboard and the passive viewer passed in an isolated ROS domain. All 1,500 scripted policy cycles matched the standalone runner exactly. Interactive headless ran at 1.000× and unpaced forward ran at 158.44× without tracing.

2026-12-30 — [MJ-ROS-001 motion follow-up](../experiments/MJ-ROS-001/MJ-ROS-001.md#follow-up-for-accepted-commands-with-little-motion) reproduced millimeter-scale travel at the inherited live limits. The calibrated live profile passed three-second forward, reverse and both lateral ROS motion checks. Exact scripted replay, keyboard, watchdog and viewer passed again.

2026-12-30 — [MJ-ROS-001 yaw follow-up](../experiments/MJ-ROS-001/MJ-ROS-001.md#follow-up-for-weak-yaw-at-the-keyboard-limit) improved single-key turning from about 10° to 20–21° with a bounded live yaw gain. The existing keyboard, full adapter regression and native payload audit passed.

2026-12-30 — [MJ-ROS-002](../experiments/MJ-ROS-002/MJ-ROS-002.md) added measured joint states, a synchronized body-frame IMU, simulation clock and all 23 internal OP3 TF edges. Live ROS cadence and timestamps passed. Native forward, turning and zero remained exact. Headless state publication reached 74.13× unpaced and 1.000× paced.

2026-12-31 — [DOCS-001](tasks/DOCS-001.md) consolidated the documentation and indexed experimental evidence, decisions and onboarding paths. The documentation review scored 88.5/100. Local links, launch argument and interface checks, OP3 Xacro expansion and both actuator evidence manifests passed. MJ-ROS-003 remains the next development milestone. [Review](../docs/project/DOCS-001-review.md)

2026-12-31 — [MJ-ROS-003](../experiments/MJ-ROS-003/MJ-ROS-003.md) added an opt-in MuJoCo soccer scene, physical foot-ball contacts and atomic ROS resets. The unchanged reference matched standalone exactly. Soccer no-contact base error stayed below 7 µm and unpaced throughput reached 66.03×.

2026-12-31 — [MJ-ROS-003-RR](../experiments/MJ-ROS-003/MJ-ROS-003.md#front-spawn-and-rolling-resistance-follow-up) moved the soccer ball in front of OP3 and ported the Gazebo rolling-resistance wrench into the MuJoCo loop. Matched rolling, foot contact, live resets and reference replay passed.
