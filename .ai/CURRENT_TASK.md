# Current Task

**RL-WALK-001 — Empty-world walking milestone demonstrated, 2026-12-23.**

The existing OP3 walked forward for 12 simulated seconds on five trials at command 0.20 m/s and gain 0.015, including two consecutive trials with the packaged launch defaults for speed and gain. One additional packaged launch timed out before inference while waiting for ROS simulation time. Forward speed was 0.056–0.059 m/s. Startup reliability and speed tracking remain open.

See the [permanent task record](tasks/RL-WALK-001.md) and [deployment guide](../docs/architecture/rl-walking-policy.md).

Operator handoff updated 2026-12-24. [Runbook](../docs/architecture/rl-walking-operations.md) · [Trial ledger and trajectories](../docs/architecture/rl-walking-evidence/README.md).

2026-12-24 — Added the [package source walkthrough](../src/rl_walking_policy/README.md) covering entry points, timestamp pairing, inference, joint mapping, lifecycle, tests and pose analysis. Documentation only.
