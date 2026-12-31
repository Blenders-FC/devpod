# GZ-UTILS-001 — OP3 Gazebo simulation utilities V1

Updated 2026-12-28 18:53 UTC. Status: Completed.

## Scope and decisions

Implement six standalone ROS 2 services for resetting or placing the existing field robot and ball. No existing Gazebo launch, assets, controllers or walking-policy source changed. The root ignore rules now expose the two new source packages for review.

The field launch in the Jazzy GPU DevPod used Gazebo Sim 8.16.0, DART and a 0.015 position gain for final validation. The actual world is `default`. The native service signatures observed with `gz service -i -s /world/default/<name>` were `Pose → Boolean` for `set_pose` and `set_pose/blocking`, `Pose_V → Boolean` for `set_pose_vector`, `WorldControl → Boolean` for `control`, `EntityFactory → Boolean` for `create`, `Entity → Boolean` for `remove`, and `EntityPlugin_V → Boolean` for `entity/system/add`. Installed `libros_gz_bridge.so` symbols confirmed single-pose, control, spawn and delete service factories. The existing SetEntityPose interface accepts an arbitrary entity plus quaternion and returns a Boolean. The fixed-target yaw contract and scene diagnostics use the two new ROS interfaces.

Native C++ Transport avoids a bridging hop and controls wall deadlines. The robot uses the stock blocking pose endpoint. A live probe showed that stock placement retained falling-ball momentum. The state system attaches through the existing world service and clears ball velocity for one physics update. Harmonic retains the velocity-command components after zeroing their values, so the system removes its commands on the next update. The stock model and ball retain their IDs. The pose target is the origin configured in the existing spawn calls. Field bounds use the painted lines, a conservative 0.20 m robot radius and the ball geometry from the existing SDF. The 0–1 m model-origin height range is a configurable V1 validation choice.

## Files

- `src/op3_gazebo_utils/` contains the entity manager and reset orchestration, native Gazebo adapter, Gazebo state system, build metadata, standalone launch, configuration, README, tests and JSONL field measurements.
- `src/op3_gazebo_utils_interfaces/` contains the two ROS service definitions and interface package build metadata.
- Updated `.gitignore`, `.ai/CURRENT_TASK.md`, `.ai/PROGRESS.md`, `.ai/NEXT_STEPS.md` and this task record.

## Verification and reproduction

Executed in `/home/ws` using the Jazzy GPU DevPod overlay. The managed sandbox failed at startup with the existing bwrap loopback error, so shell commands used the permitted escalated execution path.

```bash
source /home/ws/install/setup.bash
colcon --log-base /tmp/op3-utils-build-log build --build-base /tmp/op3-utils-build \
  --install-base /tmp/op3-utils-install \
  --packages-select op3_gazebo_utils_interfaces op3_gazebo_utils --cmake-args -DBUILD_TESTING=ON
source /tmp/op3-utils-install/setup.bash
GZ_PARTITION=op3_gz_utils_unit_tests ROS_DOMAIN_ID=76 \
  colcon --log-base /tmp/op3-utils-test-log test --build-base /tmp/op3-utils-build \
  --install-base /tmp/op3-utils-install --packages-select op3_gazebo_utils_interfaces op3_gazebo_utils
colcon test-result --test-result-base /tmp/op3-utils-build --verbose

# Export the same values in all three integration terminals.
export ROS_DOMAIN_ID=75 GZ_PARTITION=op3_gz_utils_v1_verified
# Terminal 1
OP3_SIM_POSITION_GAIN=0.015 ros2 launch op3_gazebo_ros2 robot_sim.launch.py use_rf_bridge:=false
# Terminal 2
ros2 launch op3_gazebo_utils gazebo_utils.launch.py
# Terminal 3
python3 src/op3_gazebo_utils/test/field_integration.py \
  --walking-log-prefix /tmp/op3-utils-walk-verified > /tmp/op3-utils-field-verified.jsonl
```

Both packages built. Nine gtest cases passed (colcon counts ten including its CTest wrapper). `gz sdf -k` accepted the existing field and ball models. The final field command exited 0. All six API calls and ten repeated scene resets succeeded. Invalid, concurrent, paused, and actively walking requests were exercised with the expected refusal. Both controllers stayed active, the field model pose and all three model IDs stayed unchanged, and sampled simulation time advanced from 17.051 to 34.477 seconds without decreasing during the field placement suite. The moving ball's speed dropped from 2.51931 to 0.00981 m/s in the immediate sample and 0.00100 m/s after settling. The largest immediate errors were 0.00003 m and 0.00001 rad. After walking, the robot was placed within 0.00003 m, but moved 0.02981 m from the target by the settled sample. The two final three-second walks traveled 0.157 m and 0.158 m and completed cooldown. Full requested/measured poses, residual velocities, durations and outcomes are in the [field measurements](../../src/op3_gazebo_utils/test/field-results.jsonl).

Early attempts exposed three issues. Velocity command components initially persisted and prevented normal falling; the final system removes them and the falling-ball test passed. Gazebo ServiceInfo initially added a two-second delay when the world was missing; the final adapter uses a bounded probe and passed the native timeout test. A guard probe launched during DDS discovery was initially accepted; the caller must keep command sources stopped for the procedure, and the final test verified rejection during active inference. A separate earlier post-reset walking attempt began inference and faulted on the existing synchronized joint/IMU age guard. The final field trial and a separate earlier walking-only trial both completed restart and cooldown.

## Remaining limits

Robot placement does not clear base momentum, reset joints or controller state, or reset a live policy. The caller handles normal stop and cooldown, command-source shutdown, and fresh policy startup. Scene operations are sequential, and contact can alter the settled pose. The Gazebo server must share the installed state-system path. No-GPU DevPod validation was outside this run. Follow up on an explicit policy/controller reset contract only if later experiments need dynamic reproducibility or a live interlock.
