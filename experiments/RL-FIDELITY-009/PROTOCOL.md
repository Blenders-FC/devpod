# Reproduce RL-FIDELITY-009

Use the Jazzy DevPod with the Gazebo Sim 8 development packages, CMake, pluginlib, gz_ros2_control 1.2.20, hardware_interface 4.50.0 and Python 3.12.3. The reference run used NumPy 1.26.4, SciPy 1.11.4, Matplotlib 3.6.3 and PyYAML 6.0.1 from the container. MuJoCo 3.13.0 and its import dependencies were installed in a disposable Python path. No model download, checkpoint, display or running ROS graph is needed.

From this directory in Bash, verify the saved data and reproduce with a fresh destination.

```bash
sha256sum -c SHA256SUMS
work=$(mktemp -d)
python3 -m pip install --target "$work/python" --no-deps -r requirements.txt
export PYTHONPATH="$work/python:${PYTHONPATH:-}"
./reproduce.sh "$work/rerun"
```

To analyze saved data alone, use `python3 analyze.py raw "$work/analysis"` and `python3 check.py`. Analysis needs only the numerical and plotting packages. [reproduce.sh](reproduce.sh) builds the standalone system outside the workspace, runs both engines, regenerates results and compares with the preserved run. COLCON_IGNORE keeps this fixture out of the ROS workspace build. The build warns that the installed plugin's command export API is deprecated. The tested version still implements that API.

## Inputs and isolation

* [Evidence](evidence/revisions.txt) records the DevPod, package versions, current Git revisions and hashes. Source trees had local edits. config.tar.gz preserves the in-use policy, recorder, Xacros, bridge, launch and empty-world files as observed on 29 December 2026. These are current snapshots, not proof of every historical working-tree byte. op3.urdf and expanded.sdf are the RL-FIDELITY-008 expansions at gain 0.015. feet.xml is the [Playground v0.2.0 feet-only model](https://github.com/google-deepmind/mujoco_playground/blob/v0.2.0/mujoco_playground/_src/locomotion/op3/xmls/op3_mjx_feetonly.xml) under the [upstream license](evidence/Playground-LICENSE). The [previous report](../../docs/architecture/rl-walking-evidence/gait-fidelity.md) documents the reference provenance.
* [trials.tar.gz](evidence/trials.tar.gz) retains op3-stop6/forward-1 and op3-su4-trials/timed-{3,4,5} from /tmp with original logs, poses, frames and available support data. Only the forward trial supplies targets. [run.py lines 19–60](run.py#L19) check ordering and the original 20 ms increments, then replay all actor frames. No inference or retiming.
* Both full articulated models start fixed upright at the origin, bent-knee keyframe, zero velocity, no collision geometry or floor, and a 2 s nominal hold. Roll and translation of the support stay zero. Meshes, sensors and the free base are excluded, explicit inertias retained. Hardware properties, native integrators and 1 ms Gazebo versus 4 ms MuJoCo timesteps remain as deployed. Results characterize those actuator implementations together with their native numerical solvers.
* Supported uses zero gravity. Each right joint in turn receives a +0.06 rad step for 1.5 s then ±0.06 rad sines at 0.5, 1, 2, 3, 4 Hz for 6 s each. Nominal 1 s holds separate inputs. Other joints hold nominal targets until the all-joint replay. Maximum absolute replay offset is 0.2691 rad. Gravity repeats the steps, 2 Hz and replay at −9.8 m/s². Same initial state and load law, with each engine allowed its own equilibrium. Nominal load check compares MuJoCo bias at reset with projected Gazebo wrench at 1 s.
* [response.cpp lines 43–117](response.cpp#L43) loads the installed hardware plugin via pluginlib, calls initSim with the real control description, selects position mode, writes each PreUpdate and reads every second PostUpdate. No separate servo code. The driver replaces the asynchronous publisher, forward controller and controller manager scheduling with synchronous writes to the same position command interfaces. Operational ROS delay, safety logic and lifecycle are outside this test. The model plugin runs in a temporary world with local discovery off, domain 196 and a process-specific partition.

## Data dictionary and checks

Each [supported](raw/supported/) or [gravity](raw/gravity/) directory contains a zero-based, end-exclusive segments.json in 50 Hz frame indices plus compressed NumPy arrays. Times are simulation seconds, angles rad, velocities rad/s, torques N·m. Joint columns follow command.npz names throughout.

| File | Fields |
|---|---|
| command.npz | names, q0, dq0, gravity, issue (logical publication time), command (requested 20-vector) |
| gazebo.npz | apply (first write time per target), t (post-step sample), target (read-back position interface), velocity_cmd (JointVelocityCmd), q, dq, wrench (transmitted torque projected on joint axis), base_error (translation and Euler norms) |
| mujoco.npz | apply (ctrl assignment time), t (post-step sample), target (held ctrl), q, dq, effort (actuator force used in step), gravity_bias (qfrc_bias, includes velocity terms during motion) |

The command is issued synchronously at the integration boundary. Gazebo stamps the upcoming step by its end time, so the write boundary is that stamp minus 1 ms. MuJoCo records time before mj_step. Inputs and efforts on each native row cover the interval ending at t. No ROS publication timestamp exists. Both readbacks matched every requested target exactly. Maximum issue/application difference was 6.45×10⁻¹¹ s. [check.py](check.py) checks initial pose by reversing the first position increment, and verifies velocity integration across all samples. The first gravity run exposed an invalid post-step reset assertion, corrected before retaining the final run.

Gazebo briefly departed from zero commanded speed on seven undriven joint samples at 2.001 and 114.501 s in zero gravity and all 20 at the first gravity tick. These samples are retained. The largest driven velocity residual was below 1.8×10⁻⁸ rad/s. [Independent reproduction](results/repeatability.txt) matched every native array exactly. Native counts were 158,540 and 46,540 in Gazebo, 39,635 and 11,635 in MuJoCo. The fixture checks SDF validity and logs the loaded DART engine in [supported.log](raw/supported.log) and [gravity.log](raw/gravity.log).

## Analysis conventions

[analyze.py lines 23–130](analyze.py#L23) checks applied commands and computes RMS of post-step q minus the target held during each step. For sines, discard 2 s, project the last four integer-cycle seconds onto the driven frequency and divide by the exact held-input fundamental (interval center and sinc correction). The positive lag convention includes native integration effects. No phase shifting. For steps, use the preceding and final 200 ms means, interpolated 10–90% rise, overshoot relative to achieved change and 5% of requested step for both settling bands. NaN means the requested band was not maintained. The ratio column denotes step change, harmonic gain or replay peak-to-peak ratio as applicable. Timing and phase are only reported where defined. MuJoCo saturation counts physics samples at the force cap. Blank Gazebo torque fields are unavailable. The ideal trajectory uses exact exponential propagation under each held target. [Historical validation](analyze.py#L132) starts at the first recorded position and scores only [2,5) s.
