# MJ-PERF-001 — OP3 native MuJoCo CPU baseline

The host walking reference uses **MJX-JAX**. Both `run_policy.py` and `teleop.py` use the host `FixedCommandJoystick` override of Playground's OP3 environment, which explicitly sets `impl="jax"`. The Playground default of Warp is overridden. The reference's interactive viewer copies MJX state into `MjData` for display. Native execution in this experiment uses `MjModel`, `MjData` and `mj_step`, with the existing workspace NumPy actor imported without ROS.

## Reproduce and migrate

Use Python 3.12.3 and [requirements.txt](requirements.txt) for headless deployment. The tested rendering modules were GLFW 2.11.1 with X11/GLX for the passive viewer and PyOpenGL 4.0.0 with Mesa OSMesa for RGB. The run used an AMD Ryzen 7 5800H host and Mesa 25.2.8 llvmpipe for software graphics. JAX 0.12.2, mujoco-mjx 4.2.0 and Playground 0.2.0 belong to the reference comparison. An isolated Python import path containing only the core MuJoCo files, NumPy and the workspace actor completed a 500-cycle forward walk at 148× real time. JAX, MJX, Playground, rclpy, GLFW and PyOpenGL were absent from that import path. The host comparison also uses the existing `environment.py` and `policy.py`.

For migration, keep the NumPy-only `rl_walking_policy/policy.py` and its package initializer available on the Python path. The actor source was inspected at package revision `c37981d406d0d0887c2b89eb6ab6a3bad0f889db`. Provide these assets locally through the three CLI paths:

- `--xml-dir` points to the two installed Playground OP3 files `scene_mjx_feetonly.xml` and its include `op3_mjx_feetonly.xml`. SHA-256 values respectively `072b184a587fc1c35b42188d1efd7066d4582ec1964b53fbbcc593a698c88ac5` and `c499eaf0583e44b52fed179b6df76cf84df04fc000bb8ced5e57b3f5f7b8d9f6`.
- `--menagerie` points to Menagerie revision `0b8773ab17a2472e819ac366cd9f73d4df352435`. Retain `robotis_op3/assets/*.stl` and `robotis_op3/assets/simplified_convex/*.stl` with their original directory layout. The robot XML's mesh declarations list the exact filenames. Keep both directories because the runner replicates Playground's basename-based VFS insertion order, including the later convex entries. The reference Menagerie symlink resolved to this checkout.
- `--policy` points to `policies/baseline/policy.npz`, SHA-256 `9546d5a2a33210157ccb2c8538009794371b33c3fcc800bcb53e5266cd8c343d`. Layer widths are 147 → 128 → 128 → 128 → 128 → 40.

Run from the workspace root using the existing host environment, with output paths writable. For a later standalone environment, create a Python 3.12 venv, install `requirements.txt`, set the three asset paths to the staged files and invoke the same benchmark. For rendering, add the applicable Python graphics packages and system libraries.

```bash
cd experiments/MJ-PERF-001
ref="$HOME/robotics/mujoco_op3"
py="$ref/.venv/bin/python"
xml="$ref/.venv/lib/python3.12/site-packages/mujoco_playground/_src/locomotion/op3/xmls"
args=(--xml-dir "$xml" --menagerie "$ref/mujoco_menagerie" --policy "$ref/policies/baseline/policy.npz")
export PYTHONPATH=../../src/rl_walking_policy PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
"$py" benchmark.py "${args[@]}" --mode physics
"$py" benchmark.py "${args[@]}" --mode policy
LIBGL_ALWAYS_SOFTWARE=1 MUJOCO_GL=glfw "$py" benchmark.py "${args[@]}" --mode viewer
LIBGL_ALWAYS_SOFTWARE=1 MUJOCO_GL=osmesa "$py" benchmark.py "${args[@]}" --mode rgb
LIBGL_ALWAYS_SOFTWARE=1 MUJOCO_GL=osmesa "$py" benchmark.py "${args[@]}" --mode rgb --render-every 4
JAX_PLATFORMS=cpu "$py" compare_reference.py --reference "$ref" --command 0.4 0 0
JAX_PLATFORMS=cpu "$py" compare_reference.py --reference "$ref" --command 0.25 0 0.25
```

## Control contract

Every run starts at the `stand_bent_knees` keyframe qpos, converted through float32 as in MJX, with zero velocity, controls and action history. Reset populates the newest observation and leaves the two older frames zero. The model runs at 4 ms per step and holds each position target for five steps, giving 50 Hz policy updates. Each 49-float frame contains site-local gyro (rad/s), IMU site's world-frame +Z axis, command `[body vx, body vy, yaw rate]` (m/s, m/s, rad/s), 20 joint position offsets from the keyframe (rad), and 20 previous normalized actions. The newest frame comes first. The frame uses the sensors produced by the last physics step, and appends the action stored *before* the current cycle updates that slot. That ordering preserves Playground's action-history lag. Frame clipping is ±100 with zero observation noise and no velocity kicks.

The actor normalizes by checkpoint mean and standard deviation, applies four SiLU layers, then takes tanh of the first 20 outputs. Targets are keyframe angles plus 0.30 rad times the actor output, clipped to per-actuator control ranges (±3.141592 rad). The 20 position actuators follow MJCF order. Reference settings include position gain 21.1, joint damping 1.084, armature 0.045, friction loss 0.03 and force range ±5 N·m. The XML uses one solver iteration, five line-search iterations, Euler damping disabled and foot-box friction 0.8/0.02/0.01. The reference runtime sets CCD iterations to 10. The runner keeps the model contact parameters and retains the reference fall guards on actuator bounds, torso height below 0.21 m and IMU +Z component below 0.85.

## Measurement method

Each native mode is a fresh process with 500 control cycles (10 simulated seconds) at command `[0.4, 0, 0]`. Physics-only holds the stand pose and exercises physics without running the actor. Its contact workload can differ from walking. The viewer synchronizes every cycle and renders asynchronously at its display cadence. The offscreen renderer produces and reads back one 640 × 480 RGB image every second or fourth cycle, equivalent to 25 or 12.5 frames per simulated second. Neither mode encodes video. All throughput measurements run unpaced. The timed wall includes loop and telemetry overhead. Cycle timing excludes visualization and telemetry. RSS is process peak, including model load and, where applicable, renderer startup. Initialization, warm-up and JIT compilation are recorded separately. Viewer sync duration measures the simulation thread's cost, while wall-time comparison also captures contention from the GUI thread.

## Native performance

| Mode | Wall s | Real-time factor | Physics steps/s | Actor mean / p95 ms | Control mean / p95 ms | Peak RSS MiB |
|---|---:|---:|---:|---:|---:|---:|
| [Physics only](physics.json) | 0.038 | 265.53× | 66,382 | — | 0.073 / 0.086 | 95 |
| [Physics + NumPy](policy.json) | 0.062 | 161.70× | 40,426 | 0.031 / 0.037 | 0.121 / 0.146 | 95 |
| [Physics + NumPy + passive viewer](viewer.json) | 0.116 | 86.36× | 21,590 | 0.044 / 0.072 | 0.160 / 0.288 | 1,204 |
| [Physics + NumPy + RGB at 25 Hz](rgb.json) | 11.740 | 0.85× | 213 | 0.074 / 0.125 | 0.237 / 0.365 | 970 |
| [Physics + NumPy + RGB at 12.5 Hz](rgb-12.5hz.json) | 6.175 | 1.62× | 405 | 0.059 / 0.119 | 0.203 / 0.357 | 965 |

Model and actor initialization took 78–83 ms across the runs above. Headless warm-up was under 0.4 ms. Viewer initialization and first synchronization took 786 ms and 3 ms respectively, with sync averaging 0.066 ms/call (p95 0.120 ms) across 500 calls. Total viewer-mode wall time rose by 54 ms over headless walking. The first viewer run hit a GLFW teardown crash after emitting measurements. The benchmark now waits for the passive viewer thread to close outside the timed region, and the reported viewer run exited cleanly.

OSMesa initialization was 0.48–0.60 s and first-frame warm-up was 0.08–0.54 s. At 25 Hz, each RGB frame averaged 46.46 ms (p95 54.86 ms), accounting for 98.9% of elapsed time. At 12.5 Hz, the frame cost was 48.56 ms (p95 52.24 ms). Both runs returned 480 × 640 × 3 RGB with a nonconstant pixel range. Rendering is the bottleneck when RGB throughput misses real time. Headless native physics averaged 0.071 ms per five walking substeps, the largest component of the 0.121 ms control cycle.

## Matched reference comparison

Both backends completed 500 cycles per command with no termination. Comparison uses seed 42, zero noise, the same NPZ and fixed commands, and checked initial qpos, qvel, controls and observation. Model checks matched mesh vertices, masses, inertia, solver options, contact properties and actuator arrays. Replaying the NumPy actor on the 1,000 saved JAX observations agreed within 3.88e-7 in normalized action. First-cycle target differences were below 6.0e-8 rad and generalized position differences were below 6.5e-7. The endpoints differ after repeated closed-loop contact steps, consistent with backend numerical differences. Both drift laterally on the forward command, and native forward drift was smaller in this trial. The two trials showed no locomotion regression against the reference.

| Command vx, vy, wz | Native / MJX-JAX RTF | Native / MJX-JAX final XY, m | Native / MJX-JAX mean body vx, vy, yaw rate |
|---|---:|---|---|
| [0.40, 0, 0](reference-forward.json) | 158.31× / 12.64× | (3.996, −0.828) / (4.009, −0.916) | (0.406, −0.047, −0.015) / (0.409, −0.049, −0.017) |
| [0.25, 0, 0.25](reference-turn.json) | 150.66× / 13.24× | (0.583, 1.679) / (0.564, 1.680) | (0.223, 0.008, 0.236) / (0.224, 0.009, 0.236) |

The CPU reference reached 3,160–3,310 physics steps/s and used 1,225–1,234 MiB peak RSS. Full JAX cycle mean/p95 was 1.40/1.77 ms forward and 1.34/1.64 ms turning. Separately timed JAX actor calls, including dispatch and synchronization, took 0.024/0.029 ms and 0.024/0.032 ms. Both cycle signatures were compiled before timing. Reset and cycle warm-up took 16.9–17.0 s combined, plus about 0.02 s for velocity telemetry JIT and 0.065 s to compile the separately timed actor. The reference comparison measures the existing inference and environment step, including its reward calculation. The deployment loop omits training rewards. This measures the runtime improvement available from the deployment path, with no backend-only speedup claim.

## Recommendation

**Use native CPU MuJoCo for the single-robot baseline.** Headless throughput exceeds real time by a wide margin. The passive viewer also ran above real time at its own display cadence. For RGB consumers, the measured software path supports 12.5 Hz at 640 × 480. Consider graphics acceleration if the application requires sustained 25 Hz capture with the same render settings.

The staged two-XML plus STL asset layout reproduced the forward motion summary exactly. All measurements are from the host and the reference's single-robot, ball-free floor scene. The ROS workspace's `/home/ws` path was unavailable on the host. The actor was accessible through the checked-out workspace source. DevPod CPU quotas and display access, soccer-field and ball contacts, multi-robot throughput, and ROS integration remain unmeasured. MJ-PERF-001 ends at the host baseline.
