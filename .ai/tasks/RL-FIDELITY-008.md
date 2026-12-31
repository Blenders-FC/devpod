# RL-FIDELITY-008 — OP3 PPO gait fidelity diagnosis

In progress, 2026-12-29 18:43 UTC. Compare the original MuJoCo policy environment with the current Gazebo path and design a ball-free benchmark. Report only. Preserve controller, weights, physics and all pre-existing edits.

Read handoff, skills, architecture, roadmap and issue notes. git status and git ls-files show dirty nested sources outside root tracking. DEVPOD=true, Jazzy, gz sim --versions 8.16.0. Ordinary shell failed at bwrap loopback setup. Escalated inspection found the reference snapshot in /tmp. Next verify provenance, actor, actuation, model, and telemetry. No runtime testing yet.

Checkpoint 18:46 UTC. The bundled baseline SHA matches the deployment. The original runner loads Playground v0.2.0's feet-only model. Retrieved tagged sources after a wheel timeout. The packaged Gazebo path defaults to field plus ball and commands velocity from position error through gz_ros2_control 1.2.20. Use explicit no-ball recording and confirm actual tracking before considering corrections.

Offline milestone 18:48 UTC. Expanded installed model includes and compared all 20 axes, offsets, controller order and 21 inertials. Original actor and local adapter agreed on 277 recorded updates. The right knee spanned 0.111 rad against 0.353 rad requested. Older contact trials support kinematic estimates only. No simulator launch or controller edits.

## Completed 2026-12-29 18:50 UTC

[Report and experimental plan](../../docs/architecture/rl-walking-evidence/gait-fidelity.md). Matched original sources using git get-tar-commit-id, sha256sum, dpkg-query, curl of tagged Playground and gz_ros2_control files, rg, nl and cmp. Both attempts to fetch the locked Playground wheel timed out. Used the v0.2.0 source tag and the existing companion snapshot instead. No installation. Xacro expansion succeeded with OP3_SIM_POSITION_GAIN=0.015. gz sdf -p returned zero with six sensor extension warnings including IMU frame tags. No ROS build, live simulation or paired benchmark for this report-only task.

Temporary Python analysis in /tmp/op3-fidelity-008 (audit.py and bracket.py) compared raw network vectors, observations, actions and targets with zero maximum difference across 277 updates, then estimated foot motion from three earlier contact-labeled walks. At seconds [2,5), median peak clearance was 5.1 mm across 23 bracketed swings. Median stance center displacement of 2.6 mm cannot establish sliding. The report records trace locations, sampling limitations and comparison sources. Temporary logs and scratch data may expire.

Decision and next step. Keep baseline unchanged. Compare identical command schedules, actuator application and tracking under matched loading, then contact-point velocity and force. Actual differences between video runs, sensor alignment, torque saturation, effective contact behavior and paired fall rates remain unknown.

Workspace files modified were the report, this record, .ai/CURRENT_TASK.md, .ai/PROGRESS.md and .ai/NEXT_STEPS.md. Existing edits retained.
