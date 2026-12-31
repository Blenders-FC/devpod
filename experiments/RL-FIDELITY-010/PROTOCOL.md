# RL-FIDELITY-010 reproduction

Use the Jazzy DevPod at /home/ws with the installed ROS 2 simulation overlay and a built op3_description. Tested Gazebo Sim 8.16.0, DART 6.13.2, gz_ros2_control 1.2.20, hardware_interface 4.50.0, MuJoCo 3.13.0. See the [009 environment](../RL-FIDELITY-009/PROTOCOL.md) for the remaining requirements. No graphical session, weights or training runtime are needed for these tests.

## Build and verify

The new [ament package](../../src/op3_reference_actuator/) is part of the outer workspace. The two launch files are in separate existing source repositories. [launch.patch](launch.patch) preserves only the selector edits against the local pre-task versions. They are already applied here. On a separate checkout first verify the same underlying OP3 and policy sources are present. The outer manifest does not provision all local sources. If missing only the launch edits, check and apply the patch from the workspace root using `patch -p1 --dry-run < experiments/RL-FIDELITY-010/launch.patch` then the same command without `--dry-run`.

```bash
cd /home/ws
source /opt/ros/jazzy/setup.bash
colcon build --packages-select op3_reference_actuator op3_gazebo_ros2 rl_walking_policy --cmake-args -DBUILD_TESTING=ON
source install/setup.bash
colcon test --packages-select op3_reference_actuator op3_gazebo_ros2 rl_walking_policy --return-code-on-test-failure
cd experiments/RL-FIDELITY-010
sha256sum -c SHA256SUMS
work=$(mktemp -d)
python3 -m pip install --target "$work/python" --no-deps -r ../RL-FIDELITY-009/requirements.txt
export PYTHONPATH="$work/python:${PYTHONPATH:-}"
./reproduce.sh "$work/rerun"
```

Use a fresh output directory and run sequentially on unused ROS domains 194, 196 and 197. Both Gazebo partitions and fixtures are process-local. The ROS stack check uses local discovery for its fixed-base test. To regenerate just the analysis, use `python3 compare.py raw "$work/analysis"`. The installed Jazzy command export API emits a deprecation warning, as in 009. SDF conversion copies the pre-existing camera and IMU extension tags with warnings. No sensor definitions were changed in production.

## What runs

1. [reproduce.sh](reproduce.sh) verifies the frozen 009 data, compiles the original baseline fixture and builds the experimental probe from the same source with [probe.patch](probe.patch) in a temporary build directory. The probe activates the plugin, reads the actual force command in PreUpdate, verifies there is no velocity command and records all terms. No upstream package is patched.
2. [bench.py](bench.py) uses the 009 input generator, full 20-joint inertial models, fixed torso, no contacts, keyframe reset, 50 Hz zero-order hold and 500 Hz reads. Native 1 ms writes read joint state every step. The supported and gravity cases reuse A and B from 009. Exact input equality is checked. The gravity subset repeats step, 2 Hz and replay at −9.8 m/s². The extra case runs all three backends on an independent mixture of 0.83, 2.37 and 3.61 Hz commands with respective amplitudes 0.05, 0.032 and 0.016 rad and joint-dependent phases, followed by ±0.26 rad steps. Half repeats the extra case on C at 0.5 ms with corresponding DART model generation.
3. [compare.py](compare.py) reuses the 009 harmonic fit, 10–90% rise, settling and RMSE conventions. Positive phase means lag. Exclude the first 2 s of each 6 s sine. Compare replay peak-to-peak ranges across all 277 targets. Inter-engine RMS compares coincident 4 ms endpoints, timestep sensitivity compares coincident 1 ms endpoints. A blank torque entry means unavailable. A NaN command settling time means the response never remained inside the band. Review acceptance.csv for PASS/FAIL. The tests here evaluate finite traces and the stated windows only.
4. [stack_test.py](stack_test.py) resolves the installed model launch's actual spawn description and checks default XML equality or reference conversion. It mounts that model, strips visual, collision and camera dependencies for headless use, keeps the production IMU, joint publisher, controller plugin, bridge YAML and position controller, and tests fresh commands around pause, controller switching and a time-only reset. This tests the ROS control path separately from synchronous system identification. No walking policy runs.

## Raw signals

Each [raw](raw/) scenario contains command.npz (ordered names, pose, issue time, requested positions and gravity), zero-based half-open segments.json and reference.npz. Initial velocity is zero. The extra case also includes fresh MuJoCo and velocity data in [009 format](../RL-FIDELITY-009/PROTOCOL.md). Times are simulation seconds. Commands are written synchronously. The issue time is logical publication, apply is the actual start of the integration interval and t is the native post-step time. Each channel except time and support error is in the same 20-column order.

- target is the position-port readback, q and dq are measured radians and rad/s. base_error holds fixed-base position and orientation norms.
- motor, viscous and friction are the applied component torques. rotor_bias is the velocity term that cancels DART's numerical damping bias. composite is the actual JointForceCmd and wrench is the separately measured projected transmitted torque, all in N·m.
- The runner checks all targets, timestamps, force components and velocities against the preceding state at each write. The offline balance additionally subtracts J × Δv / Δt from motor plus viscous plus friction and compares it to wrench. No acceleration enters the plugin.
- The [test summary](results/tests.txt) includes CTest wrappers in the actuator count. It corresponds to seven gtest cases and three pytest cases. The Gazebo launch package registered no package tests. Its installed launch is exercised by the separate stack test.
