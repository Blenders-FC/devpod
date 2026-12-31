# MJ-ROS-003 — MuJoCo Soccer Environment and Reset Utilities

In progress, 2026-12-31 UTC. Compose an opt-in soccer scene from the frozen native model, provide atomic reset services and debug state, and verify native trajectories and physical ball contacts. Confirmed the Gazebo surface dimensions and ball mechanical values. The existing service types can be reused with documented MuJoCo coordinate semantics.

Validation checkpoint. The soccer model retained the original robot properties, four robot-floor contact geometries, single floor, actuator ordering and 48 meshes. Direct test fixtures verified five physical ball pairs and first contacts from each foot. The reference matches standalone exactly. Soccer deviations start at floating-point scale before ball contact, and matched bit-for-bit between settled and airborne ball trials. A visuals-only control retained exact reference physics. ROS reset, watchdog, state and TF checks passed, along with an X11 passive viewer run. Final evidence and docs are being assembled.

## Completed

- Added `soccer_scene.py` and `soccer_services.py` and extended the native adapter, launch arguments and package install/metadata. The reference stays the default. The optional soccer scene uses the existing floor, visual markings and goals, a free sphere with five explicit pairs, and atomic placement services with opt-in debug state.
- Built with `colcon build --packages-select op3_mujoco_ros2 --symlink-install`. Ran `check_scene.py` in the pinned venv. Checked all assets, model parameters, masks, contact pairs and deterministic offline resets. Settled sphere height was 0.109973 m. One-second 0.40 m/s input trials displaced the ball 0.122 m and 0.256 m in X with foot contact and no falls.
- Ran `check_ros.py` on localhost domain 175. All six reset operations passed, including invalid requests and clearing a prior command. Joint, IMU and clock timestamps advanced monotonically, and all 23 TF edges continued. Reference trials matched the standalone bundle exactly. Soccer base differences stayed below 7 µm, with identical robot trajectories between grounded and airborne ball controls. A 500-cycle visuals-only control matched the original physics bit-for-bit.
- Soccer reached 66.03× untraced with state output and TF enabled, and 1.000× paced. The software viewer completed a 500-cycle custom-pose/custom-ball launch and exited cleanly. All 89 native hashes, venv `pip check` and system CvBridge image round-trip verified.
- Validation fixes included using actuator transmissions for hinge indices and floating-point values for generated ROS SetScene messages. The first reference-state recheck missed two best-effort joint samples during startup, while the isolated rerun passed all existing cadence and TF assertions.
- Added the [migration report](../../experiments/MJ-ROS-003/MJ-ROS-003.md), two focused validation scripts and machine-readable results. Updated subsystem, research index, decisions, known issues and handoff documentation.

Ball contact settings are provisional. Tests cover the single-robot scene and brief approaches. Recovery after a deliberately triggered live fall was outside the measured reset cases. MJ-ROS-003 ends here.

Last updated 2026-12-31 UTC.
