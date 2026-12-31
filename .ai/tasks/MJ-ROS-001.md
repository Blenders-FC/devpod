# MJ-ROS-001 — Native MuJoCo ROS 2 velocity adapter

In progress, 2026-12-30 UTC. Add a separate ROS 2 package around the frozen native Walker and verify command delivery, watchdog timing, teleoperation and exact native replay. Source inspection confirmed the existing relative `cmd_vel` Twist interface and 0.35 s default lease. The Gazebo node's gait lifecycle is specific to its backend. The adapter will retain the input limits and apply commands at native policy boundaries.

Implementation checkpoint. The package builds with colcon. A ROS launch started Python 3.12.3 in the installed MuJoCo venv and completed a 500-cycle scripted run. Per-cycle forward, turning and zero traces match standalone in the first regression campaign. A scoped live headless run passed command, rejection and watchdog checks. The campaign is being rerun after addressing validation harness shutdown and graph CLI discovery timing.

## Completed

[Migration and validation report](../../experiments/MJ-ROS-001/MJ-ROS-001.md) records the package contract, exact commands and results. Added `op3_mujoco_ros2` in the nested simulation checkout with an ament CMake manifest, launch file and adapter. Added the report, validation harness and measured JSON summary in `experiments/MJ-ROS-001/`. Updated `CURRENT_TASK.md`, `PROGRESS.md`, `NEXT_STEPS.md` and `DECISIONS.md`.

- Built with `colcon build --packages-select op3_mujoco_ros2 --symlink-install`. ROS launch logged the installed venv path with Python 3.12.3, NumPy 2.6.0 and MuJoCo 4.2.0. Verified the original 89 payload hashes after the campaign.
- Executed `/usr/bin/python3 experiments/MJ-ROS-001/validate.py`. In localhost discovery domain 173, direct ROS graph inspection and `ros2 node info` found the remapped Twist subscription. Clipped forward, lateral, yaw and zero arrived at policy boundaries. Nonfinite, combined and below-threshold inputs were rejected. Watchdog selected zero 354.96 ms after the last valid command. The keyboard package passed with an existing executable and topic remap. Headless, keyboard and passive viewer processes exited cleanly.
- Matching standalone and adapter runs completed 500 policy and 2,500 physics steps each for forward, turn and zero. Per-cycle time, fall flag, actions, joint positions, base and torso quaternion matched exactly. A separate timeline switched commands at zero-based cycles 25 and 50. Paced headless was 1.000×, unpaced forward without trace was 158.44×, and receipt-to-consumption averaged 8.31 ms with p95 15.61 ms in the main live check.
- During validation, a first overlay source command targeted the wrong setup location. The workspace-level setup worked. The keyboard harness initially signaled only the `ros2 run` parent and timed out during cleanup. Signaling its foreground process group worked. A short CLI discovery window was intermittent. The longer no-daemon wait passed and the harness independently validated the graph directly.

The live directional tests exercised short command pulses. Sustained directional gait and physical stopping behavior remain unverified. The simulator remains on the existing ball-free scene, and the OpenCV stack remains in the system Python environment. Task ends at MJ-ROS-001.

Last updated 2026-12-30 UTC.

## Reopened — translational motion report

The user observed accepted forward, backward and lateral commands without visible travel. Reproduce sustained commands at the live limits and compare with the unchanged native actor before changing the adapter.

The frozen native actor reproduced the problem after standing at zero. Ten-second input trials at +0.20, −0.20 and ±0.15 moved only millimeters or about a centimeter. Higher inputs generated normal translation, and isolated transitions to zero completed without a fall in the tested native runs. Added the default live `walk` translation profile and a `direct` compatibility option. The change applies only at the live ROS command boundary. Sustained ROS trials are in progress.

Completed the follow-up. Sustained ROS tests at default keyboard settings measured 5–7 mm in direct mode versus 1.069 m forward, 0.846 m backward, 0.706 m left and 0.803 m right with the default `walk` profile over about three seconds. All eight trials returned to zero and ended without a fall. `colcon build --packages-select op3_mujoco_ros2 --symlink-install` and the full validation harness passed again, including exact native replay, keyboard, viewer and watchdog. The native payload audit passed all 89 hashes.

Changed `adapter.py`, `launch/velocity_adapter.launch.py`, the MJ-ROS-001 validation harness and report. Added [translation and revalidation results](../../experiments/MJ-ROS-001/translation-results.json). Raw traces are in `build/mj-ros-001-motion/`. Restart any existing adapter launch to apply the new default. Small lateral requests in the original gait dead zone can still produce little motion. The three-second runs do not establish sustained or precise low-speed tracking.

## Reopened — yaw response follow-up

The user reports weak or intermittent turning at the keyboard's ±0.40 rad/s request. The keyboard publishes for 0.7 s after an isolated keypress and caps the request at 0.40 rad/s. The native actor consumed ±0.40 rad/s and turned about 10° during a settled 0.7 s pulse. A signed native sweep from reset, settled stand and forward walking found that ±0.60 rad/s turned about 20–23° in the same interval. Both values completed the tested three-second commands and subsequent zero without a fall. Validate a bounded live yaw gain through the existing keyboard.

Completed the yaw follow-up. The adapter keeps the Twist yaw envelope at ±0.40 rad/s and now applies a validated live gain of 1.5 by default, with 1.0 available for literal inputs. A/D taps using the existing keyboard produced +19.7° and −21.3°, compared with +10.1° and −10.2° at unit gain. Both runs completed without falling. Rebuilt the package and reran the full validation. The first viewer harness run published before recording an idle sample. Waiting briefly after readiness resolved the harness race and the rerun passed, including scripted trajectories, the live watchdog and keyboard, and viewer shutdown. All 89 native payload hashes verified. See [yaw results](../../experiments/MJ-ROS-001/yaw-results.json) and logs in `build/mj-ros-001-yaw/`.

Changed the adapter, launch file, the validation harness and MJ-ROS-001 report. Added yaw results JSON and updated the handoff. Existing launched processes need a restart to pick up the new default.
