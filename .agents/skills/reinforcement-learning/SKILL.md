---
name: reinforcement-learning
description: Use when exploring or implementing RL/PPO for BlendersFC simulation. First determine whether an RL stack exists; keep algorithm advice separate from verified project capability.
---

# Reinforcement learning and PPO

## Read first
- Follow `AGENTS.md`; read `docs/project/roadmap.md`, `docs/architecture/simulation-architecture.md`, and environment constraints in `docs/development/gpu-and-no-gpu.md`.
- Inspect repository manifests and source for an existing trainer, environment wrapper, policy, checkpoint and simulator API. Do not assume Isaac Lab, Stable-Baselines3, Gymnasium or a PPO implementation is installed.

## Workflow
1. Verify current ROS/Gazebo stack, GPU/container resources and available simulator interfaces before recommending a training framework. Isaac Lab is a distinct Isaac Sim/GPU stack, not a drop-in Gazebo dependency.
2. Specify the MDP before code: observation/action dimensions and units, control/update rates, reward terms, termination/truncation, reset/randomization, episode limits and evaluation metrics.
3. For PPO, identify policy/value networks, rollout horizon, minibatch/epoch setup, clipping, discount/GAE, entropy, normalization, seeds and checkpoint metadata. Treat defaults as hypotheses to measure.
4. Prevent reward shortcuts: log component rewards, failures, action saturation, falls, progress and distributions; evaluate frozen policies across held-out seeds and scenarios.
5. Keep training reproducible: document simulator and package revisions, configuration, random seeds, compute requirements and artifact provenance. Compare baseline behavior before expensive runs.

This skill provides simulation research guidance only. It does not authorize training jobs, external installs, downloads, hardware use, or policy execution. No RL trainer is considered present until repository evidence confirms it.
