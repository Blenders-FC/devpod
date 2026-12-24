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
