# RL-COOLDOWN-003 — OP3 cooldown stability

2026-12-27 UTC. In progress. Study stopping across gait states and compare one targeted cooldown change against the accepted RL-SMOOTH-001 implementation, with directional regression checks. GPU DevPod blenders, ROS Jazzy, display :1. Keep the previous reversal setting reverted.

Reused prior raw traces. The rejected reversal candidate's abnormal stop rose from 0.036 rad at cutoff to 0.181 at +0.2 s and 0.281 at +0.4 s before the tilt guard fired at 0.562 rad. The last measured knee flexion difference and its rate were −0.065 rad and −0.601 rad/s. The corresponding control had −0.041 rad and +0.643 rad/s and completed cooldown. This is evidence of different stop configurations and motion, with contact and the causal role of phase unresolved. Fresh controls vary stop time by 120 ms at one constant forward command. Record a fixed 1.2 s horizon from cutoff in both conditions to detect falls after a shorter ramp.

Fresh controls completed three forward stop schedules and one clockwise stop. Forward peak stop tilt was 0.070, 0.061 and 0.170 rad at 5.00, 5.12 and 5.24 s, with knee flexion differences +0.049, +0.039 and −0.084 rad. Candidate uses the same linear ramp with a 0.50 s duration so the stand position is requested earlier, at twice the target slope. Candidate build and 33 tests passed. In the first three paired trials, shortening the ramp raised horizontal speed RMS from 0.071 to 0.143, 0.090 to 0.126 and 0.096 to 0.103 m/s. It raised roll/pitch gyro RMS in all three, despite lowering peak tilt in the 5.24 s case. These outcomes justify restoring the accepted setting after the remaining directional checks. Measured stop states varied across repeats as well.

## Final checkpoint — 2026-12-27 UTC

Status: Paused after the requested cycle. The half-second ramp completed all twelve simulation trials but increased stop roll/pitch gyro RMS and horizontal speed RMS in all four fresh comparisons. Median RMS values changed from 0.239 to 0.396 rad/s and 0.080 to 0.134 m/s, respectively. Peak tilt for the latest forward cutoff decreased from 0.170 to 0.078 rad, with a different relative knee velocity at cutoff. The four controls and all candidate cases completed the 1.2 s observation window. Eight signed/mixed-direction regression cases and the two prolonged reversal cases finished without guards. Every measured run retained a 20 ms maximum policy interval and had zero actor outputs after stop. The previous tilt fault with the rejected faster reversal remains unresolved.

The controller and its test source were restored using the reverse of the comparison patch after rejecting the candidate. The installed controller matched the restored source. Commands executed: `gz sim --versions` reported 8.16.0, the archived recorder and measurement commands ran in the Jazzy GPU DevPod, both builds of `colcon build --packages-select rl_walking_policy` succeeded, and `colcon test --packages-select rl_walking_policy` plus `colcon test-result --test-result-base build/rl_walking_policy --verbose` reported 33 candidate and 32 restored tests with zero errors, failures or skips. Both scripts passed `python3 -m py_compile`. Root and package Git diff checks passed.

Modified paths:
- `src/rl_walking_policy/tools/record_locomotion.py` and `src/rl_walking_policy/tools/measure_locomotion.py` for the stop schedules, observation horizon and cutoff-state metrics.
- `docs/architecture/rl-walking-evidence/cooldown-stability.md`, `cooldown-stability-metrics.json` and `cooldown-duration.patch`.
- `.ai/CURRENT_TASK.md`, `.ai/NEXT_STEPS.md`, `.ai/PROGRESS.md`, this task record and the preserved prior handoff `.ai/tasks/RL-REVERSAL-002.md`. Existing launch changes preserved.

Next: label stance/support offline with simulation contact and repeat stops at comparable measured states. If an onboard proxy predicts these states, use it to structure a phase-aware transition trial while preserving the watchdog. Matched actuator response and quantitative contact/slip measurements remain open. [Reproduction and comparison](../../docs/architecture/rl-walking-evidence/cooldown-stability.md).

2026-12-27 handoff: RL-SUPPORT-004 takes up the matched support-state experiment. The original one-second controller remains the accepted baseline.
