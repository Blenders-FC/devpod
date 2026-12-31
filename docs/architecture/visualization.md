# Visualization

## Components and current launch coverage

**Verified in source:** `robot_sim.launch.py` starts Gazebo, robot state publisher, OP3/ball spawners, and bridge nodes. It contains commented-out RViz startup code. It does not launch the field visualizer or `gazebo_pose_tf`. After building the packages in DevPod and sourcing the overlay, start these separately with the field simulation running:

```bash
ros2 run soccer_field_viz field_visualizer
ros2 run gazebo_pose_tf gazebo_pose_tf_node
rviz2
```

In RViz choose a fixed frame that resolves the model and marker frames, for example `map` when the Gazebo pose broadcaster supplies that root. Add RobotModel, MarkerArray and Marker displays and select the topics below. Check live stamps and frame connectivity before relying on overlap. [Pose source](../../src/gazebo_pose_tf/src/gazebo_pose_tf.cpp) · [Field publisher](../../src/soccer_field_viz/)

## Data presented in RViz

- **Robot:** `robot_state_publisher` receives the expanded `robot_description` and joint states through the simulation integration. The provided OP3 RViz config uses `/robot_description` as its description topic.
- **Robot world pose:** the separate `gazebo_pose_tf` node intends to publish `map -> base`; the Xacro connects `base -> body_link` and then articulated robot frames.
- **Field:** `soccer_field_viz` publishes a `MarkerArray` on `/soccer_field/markers` in frame `map` every second.
- **Ball:** `gazebo_pose_tf` publishes a sphere marker on `/soccer_ball/marker` in frame `map`, using a 0.22 m diameter and an offset from the Gazebo model pose.
- **Gazebo:** the Gazebo client is part of the `gz_sim.launch.py` invocation. The inspected launch supplies the world, verbosity and run arguments. GUI availability depends on the host display and container.

## Geometry and frame discrepancies

| Item | Gazebo source | RViz source | Observation |
|---|---|---|---|
| Ground surface | 7.40 × 5.40 m plane | No filled field surface; markers only | Surface is larger than the painted field. |
| Outer boundary | Approximately 6.05 × 4.05 m painted rectangle centered at zero, line centers x=±3 and y=±2 | Rectangle x=±3, y=±2 | Dimensions are close; RViz lines are line strips with width 0.025 m. |
| Center circle | Asset `circle.dae` in Gazebo field package | Center `(0.003, -0.020)`, radius 0.56 m, line width 0.052 m, z=0.011 m | RViz values are directly in current source. Gazebo mesh alignment was not independently measured. |
| Marker frame | Gazebo model coordinates copied into custom node | Field and ball markers use `map` | Assumes Gazebo world coordinates correspond directly to ROS `map`; not runtime verified. |
| RViz fixed frame | — | `body_link` in `op3.rviz` | Different from marker frame `map`; TF connectivity can make transforms possible, but view behavior and intended world anchoring need confirmation. |

Field visualizer additionally draws 6 × 4 m boundary, penalty-area lines, and 0.05 m-radius dots at x=±1.2 and the origin. Gazebo SDF penalty marks use x=±1.2. RViz penalty-area line geometry is authored at x=±3 and x=±2.4, y=±1.5. Full line-width/placement equivalence has not been visually checked.

## Reproducibility and verification

There is no current single launch that assembles Gazebo, field markers, pose/ball markers, and RViz. The manual sequence above wires the components together. The saved `op3.rviz` config has a camera image topic `/usb_cam_node/image_raw` and IMU topic `/robotis/open_cr/imu`, which differ from the topics declared in the Gazebo bridge YAML; treat this as stale or separate-device configuration until tested.

To verify a future complete setup, run the components inside the appropriate DevPod environment, inspect actual ROS topics/types, use `tf2_tools view_frames`, check RViz fixed frame and display status, and compare Gazebo/RViz field outlines and ball centers. No visual/runtime verification was performed here.
