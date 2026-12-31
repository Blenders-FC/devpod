# RL-TELEOP-001 — Simulation keyboard control
In progress. Use a separate terminal Twist publisher and opt-in external-command mode in the synchronized policy adapter. Preserve autonomous mode, actor and IMU heading hold. Enable the demonstrated +0.20 m/s operating point only. Use the existing cooldown then measured stand gate for restart. A wall-time lease handles terminal loss independently of simulation speed. Training coverage alone cannot establish stable Gazebo direction or speed tracking.

## Implementation and verification

The initial fixed-speed design was expanded to 0.15–0.20 m/s after simulation experiments, with selectable speed, increments and a bounded slew rate within walking. Upstream v0.2.0 samples all three command axes, 10% all-zero commands and resampling after step 500. Actual checkpoint overrides remain unresolved. No actor, observation, action or hardware configuration changes.

Files in src/rl_walking_policy: rl_walking_policy/keyboard.py and node.py, launch/policy_sim.launch.py, config/keyboard.yaml, package.xml, setup.py, test/test_velocity.py, test/test_controller.py, README.md. Guide: docs/architecture/op3-keyboard.md. Ground-truth evidence: docs/architecture/rl-walking-evidence/keyboard-trials.csv. Updated current task, previous record handoff, decisions, progress and next steps. The package was already untracked at repository root. No commit.

Observed in the GPU DevPod with Jazzy, Gazebo 8.16.0: colcon build --packages-select rl_walking_policy succeeded; colcon test --packages-select rl_walking_policy and colcon test-result --verbose reported 20 tests, no errors/failures/skips. gz sdf -k on empty.sdf reported Valid. ros2 launch rl_walking_policy policy_sim.launch.py --show-args exposed command topic and mode controls. Baseline and after-run logs/pose captures in /tmp/tele-baseline-001 and /tmp/tele-after-001 were evaluated with tools/summarize_trial.py. Each completed 601 active steps in 12 simulated seconds; only the latter fell during cooldown. Separate ROS injection exercised stale feedback, tilt fault and publisher conflict. See the guide for command matrices, results and exact operator commands.

Server-only attempt: Gazebo -s --headless-rendering with DISPLAY unset exited 139 before READY after Ogre EGL initialization failed. No upstream launch file was edited. Display-backed tests are the verified workflow. Physical deployment, independent hardware limits, and robust stopping remain open.

Final timeout hardening prevents a late renewal from masking an expired walking lease between sensor frames. Final Gazebo regression passed three further keyboard walk/stop cycles. Observer request-to-validated-echo latency was median 0.361 ms over 22 changes. Status: display-backed simulation implementation verified; paused on display-free EGL failure and repeatable stopping qualification. Next: reproduce the EGL issue independently, correlate cooldown outcome with support phase and measure settling over randomized stop times.
# RL-TELEOP-001 — OP3 keyboard locomotion

Display-backed simulation implementation verified in the GPU DevPod. Paused on display-free validation and stopping reliability. External Twist control supports forward requests of 0.15–0.20 m/s, a gated start and cooldown. Twenty tests passed. Final three-cycle keyboard regression completed. Autonomous comparison completed 601 steps both before and after; the after-run fell during cooldown. Server-only Gazebo exited 139 on EGL initialization.

[Implementation and verification](#implementation-and-verification) · [Implementation, execution and results](../../docs/architecture/op3-keyboard.md). Next: resolve headless rendering and qualify cooldown across randomized gait phases.
