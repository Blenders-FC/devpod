> Historical snapshot. See the [archive index](index.md) for provenance and current guidance.

# Project roadmap and known state

This is a repository-evidence snapshot, not a claim that every goal has been delivered. **Implemented in files** means code/config is present in this checkout; operation is not implied. **Historical** records goals or reports not runtime-verified here.

## Implemented in current workspace files

- OP3 ROS 2 package source trees, including descriptions, manager and control modules, demo/tools, and Gazebo simulation package.
- Gazebo simulation launch source with OP3 and ball spawn, ros_gz parameter bridge setup, and Robotis joint-command bridge.
- OP3 Xacro description and Gazebo sensor/joint-state declarations.
- RoboCup SPL field and ball SDF assets, plus ball rolling-resistance plugin source.
- Custom Gazebo pose/ball marker node and custom field marker publisher.
- Separate DevContainer definitions for GPU and no-GPU workflows.

All source is present in this local workspace but ignored by the outer Git repository. These entries are not confirmed reproducible from a clean clone.

## Partially wired / runtime unverified

- Gazebo/ROS joint, camera, and IMU bridges are configured, but active topics/types and controller behavior were not observed.
- `gazebo_pose_tf` declares world pose to `map -> base` TF and ball marker publishing, but it is not in the main simulation launch and its hard-coded Gazebo topic/frame assumptions are unverified.
- `soccer_field_viz` provides field markers but is not in the main launch; the README gives a manual sequence.
- RViz can be launched separately and includes an OP3 display config, but the saved fixed frame and sensor topics differ from the custom marker/Gazebo bridge setup.
- GPU and no-GPU container definitions exist, but no active DevPod workspace was available to verify either.
- The provisioning script imports dependencies and runs rosdep, but does not build; `vcs` availability is not explicit in the Dockerfile.

## Historical goals

Project discussions describe onboarding without dedicated GPUs, robotics development, future walking/perception/decision algorithms, and future multi-robot play (potentially 3v3). These are goals, not verified completed milestones. The primary GPU development path and no-GPU compatibility role are historical intent reflected in the two current DevContainer definitions.

## Priority questions before implementation

1. Decide how ignored `src/`, `scripts/`, and `stuff/` content is owned, pinned, and reproduced by a clean checkout. Verify every manifest entry and whether local custom directories contain expected Git metadata.
2. Launch the simulation in the intended DevPod and verify world input, Gazebo version, package versions, models, plugins, and the actual ROS/Gazebo topic graph.
3. Verify the custom pose node's world topic, entity names, TF conventions, simulation clock, and ball link offset.
4. Compare Gazebo/RViz field geometry and settle the RViz fixed frame and camera/IMU topic/frame configuration.
5. Validate GPU and no-GPU rendering separately, including runtime device and X server authorization.
6. Decide whether a combined visualization launch is a project goal; do not infer it from the current manually launched components.

No 3v3 behavior, end-to-end visualization, successful current build, or current runtime feature is claimed as tested by this document.
