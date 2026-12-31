# RL-REVERSE-001 — Review negative linear.x
In progress. Trace S through the receiver and actor. Measure signed body velocity in fresh Gazebo trials, verify command transitions, and document any discrepancy.

Default keyboard startup fault reproduced: backward_speed defaulted to 0.20 but validation required 0.15. The installed YAML already specifies 0.15. Aligned the code default with the validated operating point. Also found forward heading hold could reacquire while the filtered command was still negative during S-to-W; made positive filtered x a prerequisite. Reverse arming, cap, rejected small commands, direct actor sign and heading recapture now have regression coverage. Built the package and verified 29 passing tests; signed Gazebo measurements underway.

Completed. Changed rl_walking_policy/keyboard.py (default and operator instructions), node.py (positive filtered-x prerequisite), test/test_velocity.py and new test/test_keyboard.py. Updated docs/architecture/op3-keyboard.md and added docs/architecture/rl-walking-evidence/reverse-keyboard-trials.csv. Updated current task, progress and next steps. No hardware or checkpoint changes.

Fresh empty worlds, Jazzy/Gazebo 8.16.0. Three S runs completed cooldown and all 672 observed actor messages matched the negative request. Mean body vx −0.00093 to −0.00128 m/s. A 12 s autonomous comparison at −0.15 advanced 8.5 mm backward and completed cooldown; at −0.20 the robot moved 0.625 m backward but tripped the fall guard during cooldown. Two earlier autonomous starts yielded no walking interval due to sensor synchronization and clock delivery respectively. Keep the keyboard cap pending repeated stop tests.

Final commands: colcon build --packages-select rl_walking_policy, colcon test --packages-select rl_walking_policy, colcon test-result --verbose (30 tests, zero errors/failures/skips). Git diff --check in root and package. See operator guide for exact launch commands and measurement method.
Reopened: qualify an effective keyboard reverse speed in repeated simulation trials.

Recheck completed: positive backward magnitude accepts 0.15–0.20, YAML selects 0.20, and negative x clips at −0.20. Updated keyboard.py, node.py, config/keyboard.yaml, keyboard and velocity tests, operator guide, and reverse-effective-trials.csv. Colcon build succeeded, 30 tests passed. Three fresh packaged-YAML S trials completed cooldown. Longer-run stopping remains unresolved.
