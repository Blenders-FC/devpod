# DOCS-001 audit manifest

Reviewed 2026-12-31 against the workspace rooted at outer revision `f905074`, including pre-existing local changes. Git status showed modified root documentation, handoffs, ignore rules and manifest, plus untracked local experiments and source. Git boundaries and local modifications were checked separately under `src/`. The outer repository tracks no source under `src/` at this revision. The current ignore rules expose some local packages, including the nested walking repository. The manifest imports branches, skips existing directories and omits local development packages and the native runtime. The current shell reports Jazzy and Gazebo Sim 8.16.0. This supports file inspection, with prior runtime evidence scoped to its own report.

| Existing document | Purpose | Accuracy/status | Action | Proposed destination |
|---|---|---|---|---|
| Root README | Setup and manual demo | Unique screenshots and failure history mixed with stale commands | ARCHIVE | Old onboarding in archive, short new README |
| architecture/system-overview | Component and flow overview | Predates native MuJoCo, stale ownership and runtime status | REPLACE | Same path, both backends and hardware |
| architecture/overview | Older full architecture | Overlaps system overview, includes unconfirmed descriptions | MERGE | Subsystem directory at same path and snapshot in archive |
| architecture/simulation-architecture | Gazebo launch and assets | Needs opt-in actuator and tested field scope | UPDATE | Same |
| architecture/ros2-gazebo-integration | Bridge and TF contract | Source useful, evidence labels and README refs stale | UPDATE | Same |
| architecture/visualization | Marker and RViz workflow | Useful limitations, points to old README | UPDATE | Same |
| architecture/rl-walking-policy | Deployment contract and early experiments | Unique mapping and historical trials, overlapping operation | SIMPLIFY | Active model contract at same path, early results in archive |
| architecture/rl-walking-operations | Policy runbook | Useful commands and fault triage; normal stop and authority overlap | UPDATE | Same |
| architecture/op3-keyboard | Teleoperation and directional results | Unique failed/reverse trials; shared actor explanation redundant | SIMPLIFY | Same |
| architecture/rl-walking-evidence/README | Trial ledger and metrics | Unique historical measurements and assets | KEEP | Same, indexed in research |
| architecture/rl-walking-evidence/locomotion-handoff, longitudinal-reversal, cooldown-stability, support-state-stops, deceleration-ramp, gait-fidelity | Six detailed RL experiment reports | Unique comparisons, metrics, failed candidates and uncertainty | KEEP | Same, indexed in research |
| development/environment | Legacy environment manual | Overlaps setup and Gazebo docs, stale package advice | MERGE | Environment setup, short index at same path and archive snapshot |
| development/environment-setup | DevPod provisioning and build | Valid sequence, ambiguous clean-clone assumptions | UPDATE | Same |
| development/gpu-and-no-gpu | Target comparison | Useful constraints, session observations need historical framing | UPDATE | Same |
| development/known-issues | Troubleshooting | Old inspection still useful; later field and native evidence missing | UPDATE | Same |
| project/roadmap | Capability snapshot and plans | Predates completed RL and MJ milestones | REPLACE | Same, with checkable status and sequencing |
| project/agent-skill-library | Skill provenance | Unique curation evidence | KEEP | Same |
| experiments/RL-FIDELITY-009 and -010 README and PROTOCOL, -011 README | Matched response, experimental backend and aborted touchdown | Unique methods, figures, raw trace references | KEEP | Same |
| experiments/MJ-PERF-001, MJ-ENV-001, MJ-ROS-001, MJ-ROS-002 reports | Native baseline, migration, command and state validation | Unique evidence and tested command sequences | KEEP | Same |
| AGENTS.md and ten project skill entry points | Agent conventions, technical triage and handoff instructions | Existing process works; update owner links in AGENTS | UPDATE | Same paths |
| .ai/CURRENT_TASK, PROGRESS, NEXT_STEPS | Operational state | Current summary completes MJ-ROS-002; its task record still says in progress | UPDATE | Preserve latest MJ-ROS-002 state, then switch to DOCS-001 |
| .ai/DECISIONS | Legacy engineering decisions | Valuable original wording; some guarantees and teleop bounds stale | MOVE | Engineering ADRs plus legacy snapshot, pointer retained |
| .ai/tasks existing records and .ai/imports payload | Historical task context and local artifacts | Preserve task identifiers, including stopped runs | KEEP | Same, append MJ-ROS-002 completion |
| Source package READMEs including rl_walking_policy, op3_reference_actuator and op3_gazebo_utils | Source-owned interface and implementation notes | Some packages are separately versioned; useful authoritative detail | KEEP | Link from workspace docs without moving or editing |

The source of truth is the two DevContainer definitions and provisioning script, the source import manifest, each package manifest, the ROS and simulation launch files, Xacro and controller/bridge YAML, policy and adapter code, reset service definitions, and per-experiment reports and retained fixtures. Before replacing files, searched references from AGENTS, project skills, handoffs, reports and the walking package README. The latter depends on the existing policy compatibility anchor. Historical evidence and stable externally referenced paths should remain accessible.

| Deliverable | Gap identified before refactoring |
|---|---|
| D1 | No combined model of the robot, hardware software boundary and both simulator flows |
| D2 | MuJoCo buried in experiments; behavior, perception and hardware state absent from active docs; launch and interfaces scattered |
| D3 | Policy dimensions present, no progressive foundations or distinction between equations and implementation |
| D4 | Evidence split across architecture, experiments and task records, with no research index or shared reproducibility labels |
| D5 | Decisions in operational handoff, outdated statuses and overclaims of guarantees |
| D6 | Handoff mechanics work; inconsistent MJ-ROS-002 status and no authoritative docs entry for agents |
