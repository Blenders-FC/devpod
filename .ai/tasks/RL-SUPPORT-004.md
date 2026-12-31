# RL-SUPPORT-004 — Support-state stop experiment

2026-12-27 UTC. In progress. Build on the accepted one-second cooldown and the existing recorder. Add a contact sensor to a trial-local copy of the empty world so the two feet are classified using the same physics message. The simulator supplies experiment labels and fixture timing only. Run repeated +0.20 m/s forward stops requested in left, right and double support. Retain timed stops as a control. Classify on the actual policy cutoff stamp and keep mismatches visible. Activate the normal command receiver and preserve its stop and watchdog paths.

Gazebo Sim 8.16.0 published the trial-local ground sensor stream, and `gz sdf -k` accepted the instrumented SDF. A smoke run requested double contact but reached policy cutoff during left contact. Early steady gait traces show double-contact bursts lasting one 1 ms physics step, shorter than the 20 ms policy interval. Both single-contact targets have produced matched stops. The experiment retains every mismatch and startup fault. The evaluator now records exact cutoff support, stop delay and exploratory single-contact knee-proxy agreement. No runtime policy source was changed.

## Final checkpoint — 2026-12-27 UTC

Completed the support-state experiment with the accepted one-second cooldown. The setup trial and 19 comparison starts are in the ledger. Fifteen comparison runs completed, including three targeted left matches, three targeted right matches and three timed controls. Five double-target requests cut off in single contact. A right-target trial also cut off in left contact. Four startup attempts faulted before inference on existing clock or sensor guards. The longest sampled steady double-contact interval was 13 ms and recorded stop send-to-cutoff delays were 3–20 ms. Completed comparison runs had maximum policy interval 20 ms and zero inference outputs after cutoff.

For the three matched stops in each state, median peak tilt was 0.171 rad on the left and 0.116 rad on the right. Samples are small, and contact does not measure load. The less-flexed-knee rule agreed on 2,097/2,237 (93.7%) single-contact forward actor frames and 14/15 actual single-contact cutoffs. Double and unknown states were outside that proxy check. No phase-specific runtime stop is selected.

Files modified: `src/rl_walking_policy/tools/{foot_support,record_locomotion,measure_locomotion}.py`, `docs/architecture/rl-walking-evidence/{support-state-stops.md,support-state-stops-metrics.json}`, and `.ai/{CURRENT_TASK,PROGRESS,NEXT_STEPS}.md`, this task record and prior task `.ai/tasks/RL-COOLDOWN-003.md`. The instrumented SDF is generated per trial. No controller, production simulation asset, or launch source changed.

Commands/results: Jazzy GPU DevPod reported Gazebo Sim 8.16.0. `gz sdf -k` validated the trial SDF. Removing the sensor gave canonical equality with the installed empty world. Inline protobuf assertions passed for same-step left/right/double/other and fresh/stale/future stamp handling. The recorder, per-trial measurement and `--support-summary` commands ran. Python compilation passed for all three scripts. `colcon build --packages-select rl_walking_policy`, `colcon test --packages-select rl_walking_policy`, and `colcon test-result --test-result-base build/rl_walking_policy --verbose` succeeded with 32 tests, zero errors, failures or skips. Root and nested Git whitespace checks passed.

Next: validate onset/transfer prediction using independent gait commands, retain the short transfer intervals and mismatches in scoring, and evaluate a runtime stop only after an onboard-only proxy holds up near cutoff. Support load, double-contact gating, and startup clock failures remain unresolved.

Supplemental ordinary-path check: an uninstrumented diagonal run tripped the tilt guard at 0.587 rad during gait, and one fresh run completed the five-second gait and normal cooldown. Both used the stock world and neither belongs to the forward support cohorts.

2026-12-28 handoff: RL-RAMP-005 addresses the user's velocity ramp request. The accepted cooldown remains the comparator.
