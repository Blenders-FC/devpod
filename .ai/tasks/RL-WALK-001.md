# RL-WALK-001 — Deploy pretrained OP3 PPO walking policy in Gazebo

**Task ID**: RL-WALK-001  
**Status**: Empty-world walking milestone demonstrated. Intermittent simulation-clock startup remains open.  
**Last updated**: 2026-12-23

## Objective and scope

Run the baseline pretrained policy from `YauhenBichel/op3-humanoid-walking-ppo` on the existing BlendersFC OP3 Gazebo Sim model. This is simulation inference and deployment only; no training, robot model replacement, or hardware use.

## Relevant technical context

> Historical note: the sections below were written during the initial blocked investigation and preserve that point-in-time record. Later progress and corrections are recorded in the dated updates at the end; the old “no runtime” statements are no longer current.

- Workspace `/home/ws`; preserve the pre-existing modified `.devcontainer/devcontainer.json` and `repos.repos`, and pre-existing untracked `AGENTS.md`, `.agents/`, `.ai/`, docs and scripts.
- Local `src/` is excluded by root `.gitignore`; `git ls-files src` returned zero. Source findings therefore describe this checkout and are not guaranteed by a clean clone.
- `devpod list` returned no active workspaces. Host ROS 2 Jazzy tools exist, but the required GPU DevPod runtime has not been verified or launched.
- Web model card identifies Apache-2.0, baseline and staged-shoves variants, 147 observation values, 20 actions, 50 Hz, `default_pose + action_scale * tanh(mean)`, and a 4x128 swish MLP. These are model-card claims; no checkpoint was downloaded or inspected.

## Work completed

- Read AGENTS.md, handoff and all nine robotics skills, plus system overview, simulation, integration, known-issues and roadmap documentation.
- Inspected current OP3 description, Gazebo sensors, controller config, RF bridge mapping, launch file and repo manifest.
- Verified source declares the 20-joint `robotis_op3_position` forward command controller with position commands. The controller manager is configured for 500 Hz. Gazebo description declares a body IMU at 50 Hz and a joint-state publisher; `ros_gz_bridge` maps joint states and IMU. RF bridge uses the same explicit 20-joint array order as the position controller.
- Found repository manifest/source reproducibility is unresolved: all `src/` files are ignored and none are root-Git tracked.
- Tried a temporary shallow clone of the original `humanoid-companion` reference repo; the fetch disconnected before checkout. Its public README confirms an exact Playground observation builder and 50 Hz loop, but full source/parity tests are not yet inspected.
- No implementation, policy download, build, tests, or Gazebo run has occurred. No walking claim is made.

## Files modified

- `.ai/CURRENT_TASK.md`
- `.ai/tasks/RL-WALK-001.md`
- `.ai/PROGRESS.md`
- `.ai/NEXT_STEPS.md`
- `docs/architecture/rl-walking-policy.md`

## Commands executed and results

- `git status --short --branch`: observed initial unrelated modifications in `.devcontainer/devcontainer.json` and `repos.repos`, plus pre-existing untracked docs/state/AGENTS/scripts.
- `git ls-files src | wc -l`: `0`.
- `devpod list`: no active workspace rows.
- `git clone --depth 1 https://github.com/YauhenBichel/humanoid-companion.git /tmp/humanoid-companion-rlwalk001`: failed with `fetch-pack: unexpected disconnect while reading sideband packet`; source not obtained.
- Web lookup of Hugging Face model card and GitHub project README: model card confirms policy facts listed above; reference README confirms parity-tested observation builder and bundled `op3_walk.npz`, but does not provide checkpoint content here.
- No tests or simulation commands executed.

## Compatibility findings and decisions

- **Control interface**: promising source-level compatibility. Existing controller accepts 20 position targets in named configured order; actual runtime interface remains unverified.
- **Joint mapping**: Gazebo/controller order is explicitly `r_sho_pitch,l_sho_pitch,r_sho_roll,l_sho_roll,r_el,l_el,r_hip_yaw,l_hip_yaw,r_hip_roll,l_hip_roll,r_hip_pitch,l_hip_pitch,r_knee,l_knee,r_ank_pitch,l_ank_pitch,r_ank_roll,l_ank_roll,head_pan,head_tilt`. Policy actuator metadata/order has not been obtained, so action order/sign/default-pose compatibility is unresolved.
- **Observation mapping**: joint positions and IMU signals are declared available. The available `sensor_msgs/Imu` bridge declares a sensor frame but the Xacro has an apparent `/cam_gazebo_link` IMU frame mismatch; actual topic, orientation and coordinate convention have not been runtime checked. The policy's exact concatenation, history order, reset history and action memory are not reconstructed from original source yet.
- **Simulation dynamics**: Gazebo contact coefficients in the OP3 Gazebo Xacro include 0.2 on many links and 1.5 on feet; timing/physics config and effective actuator gains/dynamics have not been compared with MuJoCo. The robot Xacro has broad ±0.9π revolute limits, but exact checkpoint default pose remains unavailable.
- **Decision**: do not implement or activate a controller until exact reference observation/action metadata and the baseline checkpoint are inspected. No silent adapter assumptions are acceptable.

## Known problems and unresolved questions

- Need a working GPU DevPod workspace and to verify ROS/Gazebo/plugin versions inside it.
- Need the exact HF baseline file path, metadata, artifact integrity/hash, and baseline license evidence. Download is pending.
- Need complete original reference implementation: observation components and their order/history semantics, actuator ordering, timing and safety logic.
- Need compare checkpoint actuator_names/default_pose with current Gazebo joints, including axis/sign semantics and limits.
- Need establish actual runtime topics, joint ordering, timestamps, IMU frame/data, Gazebo timestep and controller behavior.
- Cannot claim successful inference or walking until tested in the existing simulation for at least ten continuous seconds.

## Next steps

1. Restore access to the required GPU DevPod workspace (or provide an active workspace). Do not use the host as a substitute for Gazebo test evidence.
2. Inspect original humanoid-companion policy/observation source and the exact Hugging Face baseline checkpoint; record SHA-256 and metadata.
3. Complete explicit compatibility tables; only proceed if observation/action contracts can be matched without guessing.
4. Implement isolated NumPy inference and a ROS adapter using the existing position controller; add the requested parity and contract tests.
5. Build in DevPod, inspect live topics/timing, run staged simulation tests, then perform and record a >=10 s walking trial.

## Status update — 2026-12-23

**Not complete: forward walking is not reproducible yet.** Package build succeeded and all six package tests passed. In Gazebo with the existing OP3 model and the deployed baseline checkpoint, a clean forward trial at `command_vx=0.3` completed 10 seconds and 501 policy steps with `max_tilt=0.212 rad`. A repeat using the same setup tipped at approximately 6.4 seconds (`max_tilt=0.557 rad`). Therefore sustained walking has been observed once, but the reproducibility acceptance criterion is unmet.

The diagnostic position proportional gain is `0.02`. At this setting the 10-second stand-only check completed; one forward trial passed and one failed. This establishes a sensitive dynamics/stability issue, not a reliable deployment. The control adapter publishes per-joint commands through the existing robot interface to avoid competing with the RF bridge's aggregate command publisher.

The latest attempt to inspect the repeat log and reconcile shared state files was blocked before shell execution by `bwrap: loopback: Failed RTM_NEWADDR: Operation not permitted`. Investigation found that ordinary managed `exec_command` fails even for `true` and across `/home/ws` and `/tmp`, before the command starts. The read-only escalated execution path succeeds. Inside the DevPod, `/proc/self/status` reports `CapEff=0`, and `unshare -n true` fails with `Operation not permitted`; the container cannot create/configure another network namespace. The bubblewrap executable itself is not installed inside the DevPod, so the failing setup belongs to the outer managed command sandbox rather than the project or shell. This strongly indicates the outer sandbox's loopback-address setup is denied by the nested container's namespace/capability boundary. No outer runner logs or configuration are exposed here, so the exact host-side failing syscall cannot be independently confirmed. Next: inspect `/tmp/rlwalk-repro-run.log`, retain exact trial traces, diagnose the repeat failure without arbitrary policy-input changes, and repeat the 10-second forward test. Do not close this task until a reproducible pass is demonstrated.


## Progress update — empty-world focus and trial diagnosis (2026-12-23)

### Implementation and environment

- User confirmed work is already inside the GPU DevPod. Runtime commands were executed there; do not treat the prior `devpod list` no-workspace result as current. The user then directed work to the existing OP3 in `empty.sdf` first.
- `src/rl_walking_policy/launch/policy_sim.launch.py` now exposes/forwards the existing simulation `world` argument and defaults to the installed `op3_gazebo_ros2/worlds/empty.sdf`. Launch `--show-args` confirmed this default.
- Baseline checkpoint path: `~/.local/share/blendersfc/rl-walking/baseline/policy.npz`; SHA-256: `9546d5a2a33210157ccb2c8538009794371b33c3fcc800bcb53e5266cd8c343d`. It remains outside Git.
- `empty.sdf`: 1 ms physics step, RTF 1, 1000 Hz update, gravity `0 0 -9.8`; explicit ground friction `mu=mu2=1.5`, zero restitution and ODE contact values `kp=100000`, `kd=100`, `max_vel=1`, `min_depth=0.001`. The policy tests in this world keep the existing OP3 model and control architecture.
- In the OP3 Gazebo Xacro, removed a duplicate `mu1=9000` right ankle-roll foot friction entry (the foot's matching intended coefficient is 1.5). The Gazebo position proportional gain is diagnostically set to 0.02. The earlier field `model.sdf` was also given explicit contact values but is not the active test world. These “ideal” settings remove selected confounds; they do not establish MuJoCo equivalence.
- The ROS node now logs action/joint-delta/tilt diagnostics, uses a measured startup convergence gate (ramp to checkpoint default pose, max joint error <=0.08 rad stable for 0.5 s, timeout at 8 s after the ramp), and performs a one-second cooldown toward the default pose after finite runs. The gate reduced observed first policy-step joint error from as high as roughly 1.13 rad to 0.0004–0.0005 rad. It did not solve gait instability.
- `colcon build --packages-select op3_description`, `op3_gazebo_ros2`, and `rl_walking_policy` succeeded. `gz sdf -k .../empty.sdf` passed. Policy test command passed six tests; test-result reported zero errors, failures or skips.

### Trial evidence in `empty.sdf`

The early results below predate the measured startup gate; later rows use the gate. Pose traces are in `/tmp/rlwalk-empty-*-pose.txt` and logs under matching `/tmp/rlwalk-empty-*.log` names.

| Trial | Policy active interval | Result | Measured trajectory/evidence |
|---|---:|---|---|
| Earlier continuous `vx=0.20` | 34.98 s / about 1750 steps | Fall guard stopped policy after this interval | Captured pose from sim 2.04 to 21.245 s: x +0.570 m, y +0.064 m; max tilt in captured interval 0.183 rad. Pose capture ended earlier than the policy run. |
| Earlier finite run 1, `vx=0.20` | 15 s / 751 steps | Completed; max tilt about 0.119 rad; cooldown completed upright | x +0.460 m over 2.04–12.04 s; +0.718 m over 2.04–17.04 s. |
| Earlier finite run 2, `vx=0.20` | 15 s / 751 steps | Active interval completed; max tilt about 0.167 rad; fell during cooldown | x +0.387 m over 2.04–12.04 s; later tilt/fall during cooldown. |
| Gated finite `vx=0.20` | 15 s | Completed; max tilt about 0.172 rad | First-step joint error 0.0005 rad. However yaw grew to about 1.1 rad; x +0.031 m and y +0.115 m over the observed 10-second window. Stable duration is not equivalent to straight forward locomotion. |
| Latest gated finite `vx=0.30` | about 3.36 s | Fell during active inference | First-step joint error 0.0004 rad; policy log tilt reached about 0.554 rad. Pose showed yaw/lateral drift before fall. |

The earlier continuous trial demonstrates an observed >10-second policy run and measurable forward displacement. It does not meet the task's reproducibility/straight-forward criterion. Later exact-start tests show that controlling startup joint error alone does not solve the gait's heading drift/fall. Do not claim reliable walking based only on one successful run. No screenshot was captured.

### Current diagnosis and next work

- Startup pose mismatch was a real source of trial variation; the convergence gate reduced it. Remaining instability occurs during gait, including yaw/lateral drift at `vx=0.20` and a fall at `vx=0.30`.
- Analyze synchronized policy action, joint command, IMU and base pose traces to identify which phase/joints precede yaw or tilt growth. Check command ordering, signs, sensor axes/timestamps, controller tracking and left/right foot contact response before adjusting inputs.
- Repeat conservative gated trials in `empty.sdf`; record active policy duration, x/y displacement, yaw, max tilt, fall state, joint limits and sensor timing.
- Task remains in progress until forward walking is repeatable for >=10 seconds.

### Repository and execution notes

- The relevant working checkout is `/home/ws/src/...`; `/home/vicman/blenders_ws/...` was not accessible in this DevPod. Root Git ignores `src/`; nested OP3 repositories have local modifications. Preserve existing unrelated and untracked files and do not claim a clean-clone reproduction.
- The normal managed execution sandbox continues failing before shell startup with `bwrap: loopback: Failed RTM_NEWADDR: Operation not permitted`. Escalated execution was used to complete runtime checks. The exact outer runner configuration is not exposed.
- Updated shared state and architecture docs: `.ai/CURRENT_TASK.md`, `.ai/PROGRESS.md`, `.ai/NEXT_STEPS.md`, `.ai/DECISIONS.md`, and `docs/architecture/rl-walking-policy.md`.

## Repeated forward walking in the existing empty world

The baseline at command 0.20 m/s, position gain 0.015 and 50 Hz completed three consecutive 12 s runs with 601 steps each. World X advances were 0.675, 0.668 and 0.680 m. Each foot cleared the ground in alternating swings and each run completed cooldown. Two further packaged-launch trials advanced 0.688 and 0.707 m in 12 s. One other packaged launch timed out at 90 s wall time before inference while the controller reported no clock. This remains a launch reliability issue. The achieved forward speed of the five walking trials was 0.056–0.059 m/s.

The policy launch now sends one ordered position array per step with the RF command bridge disabled. The standalone per-joint path and ordinary simulation launch remain available. Control consumes a new IMU timestamp paired with joint positions within 5 ms and waits for measured pose, tilt and angular speed to settle. Observed maximum timestamp skew was 1 ms and maximum policy interval 20 ms in the five final walks. All measured positions passed the joint limit check. All five runs completed cooldown. Tuning the existing position plugin had a measurable effect: synchronized trials at 0.02 frequently veered or fell, and the two 0.04 trials that reached inference fell. Residual heading and speed errors remain.

Validated all 20 local joint axes against the reference XML. Comparing 128 seeded synthetic frames with the original humanoid-companion builder and actor gave identical stacks and maximum action error zero. Built op3_description, op3_gazebo_ros2 and rl_walking_policy. Seven package tests passed, including timestamp pairing, duplicate-frame suppression and stale-sensor shutdown. The downloadable baseline SHA-256 was rechecked. The launch guide, full joint mapping, per-trial metrics and sampled trajectories are in docs/architecture/rl-walking-policy.md and docs/architecture/rl-walking-evidence/. Raw logs and pose captures are temporary under /tmp/op3-*. No commit.

## Documentation handoff — 2026-12-24

Expanded the operator runbook, sensor and action contracts, controller lifecycle, startup diagnostics and interpretation of all 18 comparison attempts. Archived a trajectory plot computed from the retained world poses. See [operations](../../docs/architecture/rl-walking-operations.md) and [experiment record](../../docs/architecture/rl-walking-evidence/README.md). This documentation pass used existing source and trial data. No additional walking trials were run.

2026-12-24 — Added the [package source walkthrough](../../src/rl_walking_policy/README.md) covering entry points, timestamp pairing, inference, joint mapping, lifecycle, tests and pose analysis. Documentation only.

### Straight-line tracking results

In empty.sdf at command 0.20 m/s and gain 0.015, all six 12 s comparison trials completed cooldown. Peak perpendicular error was 7.2–20.1 cm with tracking disabled and 3.2–4.3 cm with tracking enabled. A separate 30 s guided walk advanced 1.623 m with 4.0 cm peak error, 1.4 cm RMS error and 0.4 cm endpoint error. One earlier 30 s launch timed out before inference while waiting for ROS simulation time. Ten package tests passed.

## Current guidance using onboard IMU heading

The packaged policy now holds its initial heading using the orientation in the existing IMU message. Joint positions and IMU data are its only robot state inputs. The Gazebo odometry publisher, bridge and ROS odometry subscription were removed. The existing track_line argument selects the new heading correction. It cannot observe pure sideways slip or compensate for drifting IMU yaw.

Three forward trials completed 12.00–12.02 s and cooldown. Peak sideways deviation was 4.3–6.6 cm. A 30.02 s trial advanced 1.707 m, ended 3.5 cm from the starting line and had 9.1 cm peak deviation. Its net heading change was 0.36 degrees. These metrics come from an independent Gazebo pose recorder. All trials used empty.sdf, command 0.20 m/s, gain 0.015 and the baseline checkpoint. Thirteen tests passed and the installed Xacro expanded without an odometry publisher. Hardware operation remains unverified.

Handoff to RL-TELEOP-001 on 2026-12-26. The latest IMU-guided evaluations above remain the autonomous reference.
