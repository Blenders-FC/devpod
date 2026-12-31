# RL-FIDELITY-011 — Closed-loop gait and free-base contact validation

In progress 2026-12-30 16:47 UTC. Compare the frozen actuators with MuJoCo after free-base safety checks. Stop on severe instability, unsafe behavior or motor limit breach. Current state and previous reports reused. Jazzy DevPod, Gazebo 8.16.0. No production edits.
Phase 1 stop. Nominal hold collapsed after 2 mm bilateral touchdown. Fixture tilt guard at 0.315 s. No walking. Analyzing drop01 only.

Stopped at mandatory safety gate. [Validation report](../../experiments/RL-FIDELITY-011/README.md). CMake fixture built after correcting Pose.hh include (deprecated export API warning). gz sdf -k valid. drop.py ran MuJoCo 3 s then DART reference, tilt stop at 315 ms. analyze.py checks passed on saved telemetry. Knee impulse −0.003699 N·m·s matched links alone, versus −0.15924 required with rotors. Motor remained capped. No more simulation after guard. B, ROS lifecycle and PPO walking untested. Next isolate constrained impulse and following bias in a separate fixture. Changes confined to experiments/RL-FIDELITY-011 and handoff files.
