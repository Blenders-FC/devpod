# MJ-ENV-001 — Native MuJoCo DevPod migration

MJ-ENV-001B met the mandatory runtime criteria in the current DevPod. The installed archive and venv are under `src/ROBOTIS-OP3-Simulations/.native-runtime/`, beside the OP3 simulation packages and outside the package build. The headless runtime uses the original runner, model, checkpoint and timing.

## Integrity and environment

The archive SHA-256 matched MJ-PACK-001. Its 89 payload hashes also passed. Direct MJCF loading resolved the included model and all 48 meshes. The native runner loaded the same scene through its original in-memory asset resolution and validated its contract with the 20 actuators and baseline actor.

- Ubuntu 24.04.5 x86-64 Docker DevPod, AMD Ryzen 7 5800H, CPUs 0–15 available and no CFS CPU quota reported. ROS 2 Jazzy and Gazebo Sim 8.16.0.
- `/usr/bin/python3.12`, CPython 3.12.3, built with GCC 13.3.0. System pip 24.0 (`24.0+dfsg-1ubuntu1.3`) installed MuJoCo Core 4.2.0 and NumPy 2.6.0 into an isolated venv.
- ROS apt builds for the compatibility check were `rclpy 7.1.13-1noble.20261212.151636`, `geometry_msgs 5.3.8-1noble.20261212.065758`, `sensor_msgs 5.3.8-1noble.20261212.093941`, `rosgraph_msgs 2.0.4-1noble.20261212.124211`, and PyYAML `6.0.1-2build2`.
- Optional graphics used GLFW 2.11.1 and PyOpenGL 4.0.0. Both contexts reported Mesa llvmpipe with LLVM 20.1.2. RGB used local OSMesa `25.1.7-1ubuntu2~24.04.2`, while the X11 viewer used system Mesa GLX `25.2.8-0ubuntu0.24.04.5`.

## Benchmarks

Each row uses a fresh process and one 500-cycle, 10-simulated-second run. The original runner warms up, resets and measures the unpaced loop separately from model and graphics initialization. The forward command is the host benchmark's `[0.40, 0, 0]`. Physics-only holds the stand pose. RGB reads back 640 × 480 pixels and omits video encoding. The viewer synchronizes with the simulation each cycle and draws asynchronously at its own cadence.

| Mode | Host RTF | DevPod RTF | DevPod loop (s) | Model + actor init (ms) | Graphics init (ms) | Warm-up incl. first frame (ms) |
|---|---:|---:|---:|---:|---:|---:|
| Physics only | 265.53× | 248.78× | 0.0402 | 83.85 | — | 0.30 |
| Physics + NumPy | 161.70× | 162.86× | 0.0614 | 83.05 | — | 0.36 |
| Software RGB at 12.5 Hz | 1.62× | 1.81× | 5.524 | 79.08 | 596.96 | 552.12 |
| Software RGB at 25 Hz | 0.85× | 0.88× | 11.371 | 80.34 | 501.85 | 77.92 |
| Software passive viewer | 86.36× | 100.62× | 0.0994 | 82.89 | 1157.35 | 2.47 |

The 12.5 Hz run produced 125 frames and the 25 Hz run produced 250. Both had nonconstant RGB output. Frame costs averaged 43.42 and 44.99 ms, respectively, so 25 Hz still falls below real time. The viewer opened via X11, completed all 500 synchronizations and exited cleanly. Results are single-run observations. [Raw DevPod metrics](results) · [Host baseline](../MJ-PERF-001/MJ-PERF-001.md)

All three policy trials started at the runner's `stand_bent_knees` reset with zero velocity, controls and action history. Each completed 500 cycles at 50 Hz without a fall guard. The complete forward and turning motion summaries exactly matched the archived **native** host summaries, including endpoint, minimum base height and velocity metrics. Zero command used the same reset and duration. MJ-PERF-001 has no archived host zero-command policy trial.

| Command `[vx, vy, wz]` | DevPod endpoint XY (m) | Mean body yaw rate (rad/s) | DevPod RTF |
|---|---:|---:|---:|
| Forward `[0.40, 0, 0]` | (3.9958, −0.8278) | −0.01539 | 162.86× |
| Turning `[0.25, 0, 0.25]` | (0.5827, 1.6786) | 0.23584 | 156.37× |
| Zero `[0, 0, 0]` | (−0.0050, 0.00009) | −0.00018 | 146.67× |

## ROS 2 compatibility

One process loaded MuJoCo 4.2.0, NumPy 2.6.0, `rclpy`, `geometry_msgs`, `sensor_msgs` and `rosgraph_msgs`. It created and round-tripped `Twist`, `Imu`, a `JointState` with a NumPy array, `Clock` and an RGB `Image` through `rclpy` serialization. The check exposes Ubuntu's package directory in that test process after the venv paths so ROS can load its system PyYAML dependency. [Serialization result](results/ros-messages.log)

This DevPod's OpenCV 4.6.0 (`4.6.0+dfsg-13.1ubuntu1`) fails during import under NumPy 2.6.0 because the extension was compiled for NumPy 1.x. The existing system Python with NumPy 1.26.4 and CvBridge `4.1.0-1noble.20261212.154911` passed image creation, serialization and RGB-to-BGR conversion. An environment exposing all system packages also produced a SciPy 1.11.4 version conflict, so the installed venv isolates the runtime wheels. Existing image-conversion nodes can continue in the system environment. Using CvBridge in the MuJoCo process would require a NumPy-2-compatible conversion stack. [Pinned environment](results/cv-bridge-numpy2.log) · [System environment](results/cv-bridge-system.log)

These results cover the exported single-robot floor scene and local ROS message serialization. Soccer field and ball contacts, multiple robots and ROS transport through an adapter are outside this validation.

## Reproduce in DevPod

Run in Bash from the workspace root. A fresh install uses system Python 3.12 and apt-provided pip. The container's `ensurepip` is absent. The venv uses only the bundled wheels for headless operation. Run the extraction block once for a fresh location.

```bash
ws="$PWD"
archive="$ws/.ai/imports/op3_mujoco_runtime.tar.gz"
base="$ws/src/ROBOTIS-OP3-Simulations/.native-runtime"
(
  set -e
  printf '%s  %s\n' bf79cb83a41221fb37a3863405e04d82a403d7ee77139c6dd277ac2b07f65cf3 "$archive" | sha256sum -c
  mkdir "$base"
  tar -xzf "$archive" -C "$base"
  cd "$base/op3_mujoco_runtime"
  sha256sum --quiet -c SHA256SUMS
  /usr/bin/python3 -m venv --without-pip ../venv
  env -u PYTHONPATH /usr/bin/python3 -m pip --isolated --python ../venv \
    install --no-index --find-links wheels -r requirements.txt
  env -u PYTHONPATH /usr/bin/python3 -m pip --isolated --python ../venv check
)

cd "$base/op3_mujoco_runtime"
py="$base/venv/bin/python"
args=(--xml-dir models/playground/locomotion/op3/xmls
      --menagerie models/mujoco_menagerie
      --policy policies/baseline/policy.npz --cycles 500)
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
MUJOCO_GL=disable "$py" benchmark.py "${args[@]}" --mode physics
MUJOCO_GL=disable "$py" benchmark.py "${args[@]}" --mode policy --command 0.4 0 0
MUJOCO_GL=disable "$py" benchmark.py "${args[@]}" --mode policy --command 0.25 0 0.25
MUJOCO_GL=disable "$py" benchmark.py "${args[@]}" --mode policy --command 0 0 0

source /opt/ros/jazzy/setup.bash
"$py" "$ws/experiments/MJ-ENV-001/check_ros.py" messages
/usr/bin/python3 "$ws/experiments/MJ-ENV-001/check_ros.py" cv-bridge
# This diagnostic exits 1 on the observed DevPod with the pinned NumPy.
"$py" "$ws/experiments/MJ-ENV-001/check_ros.py" cv-bridge
```

Optional graphics installation and measurements use the same Bash variables. The OSMesa package is extracted locally and uses the container's existing system libraries. The viewer requires an accessible X11 display and the existing Mesa GLX libraries.

```bash
env -u PYTHONPATH /usr/bin/python3 -m pip --isolated --python "$base/venv" \
  install --only-binary=:all: --no-deps 'glfw==2.11.1' 'PyOpenGL==4.0.0'
(
  set -e
  mkdir -p "$base/graphics"
  cd "$base/graphics"
  apt-get download libosmesa6=25.1.7-1ubuntu2~24.04.2
  dpkg-deb -x libosmesa6_25.1.7-1ubuntu2~24.04.2_amd64.deb .
)
(
  export LD_LIBRARY_PATH="$base/graphics/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
  export LIBGL_ALWAYS_SOFTWARE=1 MUJOCO_GL=osmesa
  "$py" benchmark.py "${args[@]}" --mode rgb --render-every 4
  "$py" benchmark.py "${args[@]}" --mode rgb --render-every 2
)
xdpyinfo >/dev/null
LIBGL_ALWAYS_SOFTWARE=1 MUJOCO_GL=glfw \
  timeout 30s "$py" benchmark.py "${args[@]}" --mode viewer
```
