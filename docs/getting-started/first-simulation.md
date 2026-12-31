# First simulation

This tutorial uses the historical GPU DevPod empty-world Gazebo path. It exercises motion and observation without needing a field, vision node, joystick or rendering client. Allow for the initial build and checkpoint download. [Evidence and failure ledger](../architecture/rl-walking-evidence/README.md)

1. Enter the [GPU DevPod workspace](../development/environment-setup.md). Confirm that the description, simulator and walking package are available locally. The walking package and checked-out simulator changes may require a project handoff in addition to the manifest import.
2. Follow [build, launch and measure](../architecture/rl-walking-policy.md#build-launch-and-measure) through the 12-second forward request. Leave that terminal open. Expect logs for waiting, standing and policy activation before motion. A reported request of 0.20 m/s specifies the actor input.
3. While it runs, source ROS and the overlay in a second Bash terminal with the same discovery environment. Inspect a joint message and simulation time.

   ```bash
   ros2 topic echo /robotis_op3/joint_states --once
   ros2 topic echo /clock --once --qos-profile sensor_data
   ```

4. After the policy reports cooldown complete, stop the launch with Ctrl+C. A successful trial advances in the empty world and returns to a stand target. To measure actual displacement, start the pose capture before repeating the trial and use the guide’s summarizer.

If activation stalls, read the policy [clock and sensor diagnostics](../architecture/rl-walking-operations.md#diagnosing-a-stalled-or-failed-trial). For live movement, follow the [keyboard guide](../architecture/op3-keyboard.md). With an installed native runtime, the [MuJoCo state smoke test](../architecture/mujoco.md#run-and-verify) is a separate route to viewing joint and IMU output. Run one simulator per isolated ROS domain during these exercises.

DOCS-001 checked the commands against the local package and launch sources and retained the reported outcomes. The tutorial was reviewed without starting either simulator.
