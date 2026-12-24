# Agent skill library: research and curation

**Research checked:** 2026-12-23. Repository code and project docs remain the authority for project-specific behavior. External pages can change; re-check them when selecting a future dependency.

## Purpose and selection

The repository has nine small, local `SKILL.md` guides in `.agents/skills/`. They are instructions for agents, not installed software. They link agents to project docs and source rather than copying third-party material. The existing `.agents/skills/agent-handoff/SKILL.md` remains the shared task-state procedure and was not changed.

| Local skill | Use it for | Main project references |
|---|---|---|
| `ros2-development` | ROS packages, nodes, launch, interfaces, build workflow | `AGENTS.md`, environment setup, source package manifests |
| `gazebo-simulation` | Gazebo Sim worlds, SDF, plugins, physics | simulation architecture, known issues |
| `ros2-gazebo-integration` | `ros_gz`, bridge paths and data flow | integration architecture, bridge configuration and source |
| `tf2-and-robot-models` | OP3 Xacro/URDF, SDF frames, TF | integration and visualization docs, OP3 description, pose source |
| `op3-robotics` | OP3 model and package-specific changes | simulation architecture, roadmap, checked-out OP3 packages |
| `humanoid-locomotion` | walking, balance and recovery analysis in simulation | `movement_pkg`, OP3 model, project roadmap |
| `reinforcement-learning` | scoped RL/PPO design | roadmap and available simulation/environment interfaces |
| `rl-policy-deployment` | simulation-only policy interface design | integration docs and actual policy artifacts/interfaces, if any |
| `simulation-testing` | scoped validation and diagnosis | known issues, architecture docs and package tests |

Every skill requires agents to verify the active ROS distribution, Gazebo and package versions, repository configuration and actual source before issuing version-sensitive recommendations. None grants shell automation, unrestricted ROS publishing, hardware access, model downloads, or authority to command a robot.

## Candidate evaluations

### ROS 2 Copilot Skills — wimblerobotics

Source: [repository](https://github.com/wimblerobotics/ros2-copilot-skills), [skills catalog](https://github.com/wimblerobotics/ros2-copilot-skills/blob/main/docs/SKILLS-CATALOG.md), sampled [TF2 skill](https://github.com/wimblerobotics/ros2-copilot-skills/tree/main/skills/tf2-transforms), and [license](https://github.com/wimblerobotics/ros2-copilot-skills/blob/main/LICENSE).

- **Purpose/coverage:** broad catalog (README reports 158 skills) covering ROS 2, modern Gazebo/Harmonic, `ros_gz`, TF2, URDF, testing and other areas. The sampled files have the familiar `SKILL.md` format and detailed supporting material.
- **Compatibility:** documentation describes agent integrations around VS Code/Copilot and other skill-capable agents. Markdown content is portable. Codex and OpenCode can use local project skills independently of that install path.
- **Stack fit:** includes Jazzy and Gazebo Harmonic material, but a catalog entry does not prove every skill’s commands match this checkout or Gazebo 8 minor version. Verify each source before use.
- **License/maintenance:** repository declares Apache-2.0. Public catalog and repository were reachable and had recent visible activity during this review; an exact last-commit date was not established.
- **Dependencies/safety:** content-only use does not require an external runtime. Installing the full collection adds a large unrelated catalog and is unnecessary.
- **Decision:** use as a source of workflow ideas; do not vendor 158 skills. Local focused skills are independently authored and point to project docs.

### ROS 2 + Gazebo Codex Plugin — IBILETAB

Source: [repository](https://github.com/IBILETAB/ros2-gazebo), sampled [development skill](https://github.com/IBILETAB/ros2-gazebo/blob/main/skills/ros2-gazebo-development/SKILL.md).

- **Purpose/coverage:** a Codex plugin with a skill for ROS 2 and Gazebo development; sampled content explicitly distinguishes modern Gazebo from Classic and discusses bridge and debugging workflows.
- **Compatibility:** packaged as a Codex plugin, so it is not directly an OpenCode project-skill installation. Its Markdown ideas are portable.
- **Stack fit:** modern Gazebo/ROS 2 oriented and useful conceptually. Exact fit to the project's Jazzy/Gazebo Sim 8 package revisions still needs local verification.
- **License/maintenance:** README says no license is specified. Repository is small (six commits and zero stars observed in public GitHub metadata); a precise last-commit date was not confirmed.
- **Dependencies/safety:** plugin packaging is unnecessary here; no need to install it. Missing license makes copying/adapting its text inappropriate.
- **Decision:** reject as an adopted/copied skill; independently include generic version-check and bridge-debugging practices.

### Robotics Agent Skills — arpitg1304

Source: [repository](https://github.com/arpitg1304/robotics-agent-skills), sampled [ROS 2 skill](https://github.com/arpitg1304/robotics-agent-skills/tree/main/skills/ros2), [robotics testing skill](https://github.com/arpitg1304/robotics-agent-skills/tree/main/skills/robotics-testing), [RL skill](https://github.com/arpitg1304/robotics-agent-skills/tree/main/skills/robot-reinforcement-learning), and [license](https://github.com/arpitg1304/robotics-agent-skills/blob/main/LICENSE).

- **Purpose/coverage:** broad robotics skill collection with ROS 1/ROS 2, testing, reinforcement learning and simulator-specific skills. The inspected ROS 2 skill discusses Jazzy among multiple distributions; the RL skill covers PPO/SAC, MDP design, reward design and sim-to-real.
- **Compatibility:** README describes SKILL.md use with Claude, Cursor, Copilot and custom agents; the Markdown is portable, but this is not a project-specific Codex/OpenCode integration.
- **Stack fit:** mixed ROS 1/ROS 2 and multiple simulator versions. The Isaac Sim skill targets a separate Isaac stack, not Gazebo Sim 8. The general testing/RL material is useful only after filtering examples and checking APIs.
- **License/maintenance:** Apache-2.0 declared. Public metadata showed substantial activity (25 commits and 409 stars observed); exact last-commit date was not verified. README separates experimental harness tooling from skills; that harness lists Python/Node requirements and was not selected.
- **Dependencies/safety:** skill text itself can be read without tooling; experimental harness has external dependencies and is out of scope. The inspected content includes broad claims and examples whose accuracy is not demonstrated by project tests; do not import blindly.
- **Decision:** adopt concepts selectively, not files or harness. Project-specific RL and testing instructions are authored locally and explicitly evidence-qualified.

### Isaac Lab

Source: [repository](https://github.com/isaac-sim/IsaacLab), [license](https://github.com/isaac-sim/IsaacLab/blob/main/LICENSE).

- **Purpose/coverage:** a simulation and robot-learning framework, not an agent-skill library. Its RL/IL training workflows are tied to Isaac Sim and NVIDIA tooling.
- **Compatibility:** no Codex/OpenCode skill format is provided by the repository. It is not a Gazebo plugin or ROS 2 Jazzy/Gazebo Sim 8 drop-in.
- **Stack fit:** conceptually relevant to PPO, vectorized simulation and domain randomization; it adds a distinct simulator/runtime and GPU demands.
- **License/maintenance:** BSD-3-Clause is declared; upstream is actively developed and version-sensitive.
- **Dependencies/safety:** large external simulator/toolchain and suitable NVIDIA hardware are required for its normal workflows. Not installed or added.
- **Decision:** reference only if the team later evaluates an Isaac-based training environment. It is not part of the curated skill library or presumed project dependency.

### Other sources screened

- [Official Gazebo Harmonic docs](https://gazebosim.org/docs/harmonic/) and [ROS 2 integration guide](https://gazebosim.org/docs/harmonic/ros2_integration/) are authoritative technical references for modern Gazebo and the Jazzy/Harmonic pairing. They are documentation, not agent skills, and should be checked against the installed package versions.
- [Official ROS 2 Jazzy docs](https://docs.ros.org/en/jazzy/) are the distribution reference. The docs root returned access denied through the research browser in this review, so no individual ROS page was used to assert details.
- [ROBOTIS OP3 simulation documentation](https://emanual.robotis.com/docs/en/platform/op3/simulation/) is a manufacturer reference. Its exact ROS/Gazebo generation fit to the current checkout was not established; repository package manifests and source take precedence.
- `robotics-playground/skills` has a modern Gazebo Sim skill with supporting references, but its license/maintenance status was not established sufficiently for adoption; it duplicates the better-documented modern Gazebo source above.
- `BaraaLazkani/ros2-sim-skill` advertises Jazzy/Harmonic but is presented for Claude Code. Its license, maintenance and supporting automation were not verified to the standard needed for reuse; not adopted.
- No dedicated, suitably verified OP3 locomotion, PPO deployment, or RoboCup multi-agent skill was found in the screened set. The local skills therefore give scoped guidance without claiming these features already exist.

## Compatibility and safety notes

The root `.agents/skills/<skill-name>/SKILL.md` layout is listed in current [Codex skills documentation](https://learn.chatgpt.com/docs/build-skills) and [OpenCode skills documentation](https://opencode.ai/docs/skills/). Each local file uses simple YAML frontmatter (`name`, `description`) and Markdown only; no platform-specific plugin manifest or executable helper is required. Discovery behavior may evolve, so agents should use the tool's current skill list when available.

These guides are not a substitute for `AGENTS.md`, project docs, source inspection, current-version checks or task-state updates. They do not authorize hardware use, actual robot commands, model downloads, software installation, or a training job.

## Research limits

Public repositories can change after the review date. Exact last-commit timestamps were not reliably surfaced for every candidate, so the note records observable activity signals and explicitly avoids a precise freshness claim where unavailable. License status is a repository-level screen, not legal advice. No external software was installed and no project tests or simulation runs were performed for this curation task.
