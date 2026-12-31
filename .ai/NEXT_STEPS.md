# Next Steps

## Native MuJoCo soccer baseline

[MJ-ROS-003](../experiments/MJ-ROS-003/MJ-ROS-003.md) completed the soccer scene, reset utilities and brief contact smoke tests. Controlled foot-ball interaction experiments can use the reset and debug interfaces. Ball calibration, perception and dribbling are separate work. Keep the system OpenCV process separate from the pinned MuJoCo environment.

## Paused OP3 gait fidelity follow-up

Gazebo fidelity research is temporarily frozen. [RL-FIDELITY-011](../experiments/RL-FIDELITY-011/README.md) stopped on unsafe touchdown. When the work resumes, isolate the constraint impulse and following bias before revising the simulation backend. Require contact safety and lifecycle checks before the paired ball-free walking benchmark. Keep velocity default.

## Locomotion follow-up: RL-STOP-RAMP-006

Controlled stops now ramp the actor command down over 0.50 simulated seconds before the accepted joint cooldown. Repeat stops within comparable measured support states before making fall-rate or phase-specific claims. [Results](../docs/architecture/rl-walking-evidence/deceleration-ramp.md)

## Earlier locomotion follow-up: RL-RAMP-005

Startup velocities now ramp from zero and heading guidance has a bounded yaw handoff. The guided reversal still moved slowly after reaching the opposite actor request. Use the new command and pose traces to characterize that response before changing the accepted rates or cooldown.

## Earlier locomotion follow-up: RL-SUPPORT-004

Validate the offline knee-flexion proxy over independent commands and at transitions before considering runtime stop timing. The experiment matched repeated left and right contacts. Double-contact requests did not maintain that state through cutoff. Keep the accepted one-second cooldown as the comparator. See [the measurement tools and results](../docs/architecture/rl-walking-evidence/support-state-stops.md).

## Earlier locomotion follow-up: RL-COOLDOWN-003

The half-second cooldown was reverted after measured body and torso motion increased. Repeat stops within observed support-state groups before evaluating a phase-aware transition. Use simulation contact only to label the data and verify any onboard proxy separately. See [the comparison](../docs/architecture/rl-walking-evidence/cooldown-stability.md).

## Earlier locomotion follow-up: RL-REVERSAL-002

The reversal-rate candidate was reverted after a reverse-to-forward cooldown tilt guard. Characterize stopping across measured gait states before enabling a faster reversal. The original controller remains the accepted baseline. See [the comparison](../docs/architecture/rl-walking-evidence/longitudinal-reversal.md).

## Earlier locomotion follow-up: RL-SMOOTH-001

The first startup comparison is closed and the original handoff is restored. Compare Gazebo and reference MuJoCo target-to-joint response using the same bounded command before changing actuator settings. Preserve the startup fault evidence and repeat reversal with a longer hold at full negative velocity. See [the comparison and runbook](../docs/architecture/rl-walking-evidence/locomotion-handoff.md).

## Earlier walking follow-up: RL-WALK-001

The 12 s empty-world forward walking milestone is demonstrated. Diagnose the intermittent missing ROS clock at launch by recording Gazebo clock delivery, bridge activity and ROS clock subscribers from startup. Straight-line feedback has now been measured over 12 s and 30 s. Speed tracking and transfer to field surfaces remain open.

Use the [clock diagnostic commands](../docs/architecture/rl-walking-operations.md) and preserve each outcome using the [trial measurement definitions](../docs/architecture/rl-walking-evidence/README.md).

## Other repository follow-up

- Resolve ownership and revisions for imports, local source, scripts and assets before claiming clean-clone reproducibility. [Source ownership](../docs/development/environment-setup.md#source-ownership-and-reproduction)
- Verify the no-GPU DevContainer separately; the present walking evidence is from the GPU DevPod.
- Use the [documentation index](../docs/README.md) and [DOCS-001 record](tasks/DOCS-001.md) for the consolidated documentation baseline.

## Environment note

Normal managed command startup has failed with `bwrap: loopback: Failed RTM_NEWADDR: Operation not permitted`; elevated execution was needed to inspect/build/run. The underlying outer sandbox issue remains unresolved.

For eventual robot integration, verify the onboard orientation source, body-frame alignment, timestamp pairing and yaw drift before comparing heading performance. Current validation is simulation only.

- RL-TELEOP-001: quantify phase dependence and base settling during cooldown, then validate a balance-aware stop across repeated trials. Resolve EGL initialization in server-only Gazebo and repeat in the no-GPU DevPod before extending directional coverage.

- Following RL-AXES-001, characterize lateral yaw drift and directional rate tracking across longer trials before increasing command bounds.

- RL-REVERSE-001: assess stopping at different reverse gait phases before increasing the keyboard reverse limit.
Qualify longer reverse walks and varied stop phases at the new −0.20 keyboard limit.

## OP3 reset follow-up

Use the [reset procedure](../src/op3_gazebo_utils/README.md) for coordinated field trials. If future experiments need deterministic robot state or in-process walking resets, define an explicit locomotion interlock and reset contract with the controller and policy owners. Joint/IMU synchronization caused one policy restart trial to fault and remains a separate reliability issue.
