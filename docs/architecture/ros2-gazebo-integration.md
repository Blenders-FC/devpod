# ROS 2 and Gazebo integration

## Bridge paths

The main launch starts two different bridge mechanisms:

1. `ros_gz_bridge` `parameter_bridge` reads `op3_gazebo_ros2/config/bridge_parameters.yaml`.
2. The imported `rf_gz_bridge_node` reads `rf_gz_bridge/config/op3_joint_list.yaml` and maps Robotis Framework per-joint command topics to a controller command array.

The separate custom `gazebo_pose_tf_node` uses Gazebo Transport directly; it is not started by `robot_sim.launch.py`.

## Topic and frame reference

| Interface | Source declaration | Direction / use | Evidence status |
|---|---|---|---|
| `clock` (`gz.msgs.Clock` → `rosgraph_msgs/msg/Clock`) | `bridge_parameters.yaml` | Gazebo to ROS | Source mapping; reported in completed policy trials |
| Gazebo `op3_gz_joint_states` (`gz.msgs.Model`) → ROS `robotis_op3/joint_states` (`sensor_msgs/msg/JointState`) | `bridge_parameters.yaml`; publisher plugin in `robotis_op3.ros2.gazebo.xacro` | Joint state into ROS | Source mapping; exercised in completed policy trials |
| Gazebo `image_raw` (`gz.msgs.Image`) → ROS `robotis_op3/camera/image_raw` (`sensor_msgs/msg/Image`) | bridge YAML and camera sensor Xacro | Camera image | Verified declarations; topic resolution/runtime unverified |
| Gazebo `imu` (`gz.msgs.IMU`) → ROS `robotis_op3/imu` (`sensor_msgs/msg/Imu`) | bridge YAML and IMU sensor Xacro | IMU | Source mapping; exercised by the Gazebo policy |
| `/robotis_op3/<joint>_position/command` (`std_msgs/msg/Float64`) → `robotis_op3_position/commands` (`std_msgs/msg/Float64MultiArray`) | `rf_gz_bridge.cpp`, `op3_joint_list.yaml` | Robotis joint commands to forward position controller; timer republishes at 2 ms | Verified code path; active controller/runtime behavior unverified |
| `/world/default/pose/info` (`gz::msgs::Pose_V`) | `gazebo_pose_tf.cpp` | Gazebo Transport pose vector to custom node | Verified hard-coded subscription; actual world topic and delivery unverified |
| `map` → `base` TF | `gazebo_pose_tf.cpp` | Robot model pose copied from Gazebo entity named `robotis_op3` | Verified code; naming and live TF unverified |
| `base` → `body_link` TF | `robotis_op3.urdf.xacro` fixed joint `base_fixed` | Connects root pose to articulated OP3 description | Verified declaration; published TF unverified |
| `/soccer_ball/marker` (`visualization_msgs/msg/Marker`) | `gazebo_pose_tf.cpp` | Ball pose represented in `map`; fixed local link offset applied | Verified code; actual pose source/result unverified |
| `/soccer_field/markers` (`visualization_msgs/msg/MarkerArray`) | `field_visualizer.py` | Field geometry in `map` | Verified code; runtime unverified |

The bridge YAML uses topic names without leading `/` for several ROS entries. Their final resolved names depend on ROS node namespace/remapping; confirm with `ros2 topic list` in a running DevPod simulation before treating the table's written names as absolute. The source's configuration is still useful as evidence of intended mapping.

## Robot pose and TF

The URDF Xacro has a `base` root, fixed to `body_link`; articulated links descend from `body_link`. The custom pose node subscribes to a hard-coded Gazebo Transport topic `/world/default/pose/info`, searches for model name `robotis_op3`, and sends a transform whose parent is `map` and child is `base`, copying the Gazebo model pose. This gives the intended chain `map -> base -> body_link -> articulated links` when both broadcasters run and agree on names.

The code does not expose world/entity/frame parameters, check for a different world name, or use Gazebo simulation time for TF stamps. The legacy setup passed `use_sim_time:=true`; the source stamps with `get_clock()->now()` and does not explicitly consume Gazebo pose stamps. Check the active node time source before assuming correspondence with Gazebo time. Compatibility of the hard-coded topic/world name, frame semantics, and timestamps remains unresolved without runtime tests.

## Camera and IMU

The simulation Xacro defines a camera on `cam_gazebo_link` (320 × 200, 30 Hz, FOV 1.0123) and an IMU sensor on `body_link` (50 Hz). Both sensor declarations set their frame identifiers to `/cam_gazebo_link`; this is an apparent inconsistency for the IMU sensor, not a verified runtime failure. The bridge maps Gazebo topics `image_raw` and `imu`; camera info is configured in the Xacro but no camera-info bridge entry is present in `bridge_parameters.yaml`.

## Runtime coverage and remaining checks

Walking reports establish delivery of the paired joint/IMU streams and clock for completed policy trials, with some recorded clock and sensor faults. They use a direct controller array and do not exercise every bridge route. [Walking evidence](rl-walking-evidence/README.md) · [Sensor investigation](../../.ai/tasks/RL-SENSOR-007.md) · [Bridge YAML](../../src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/config/bridge_parameters.yaml)

In the matching DevPod environment, start the simulation and inspect `ros2 topic list -t`, `gz topic -l`, bridge logs, controller state, and `ros2 run tf2_tools view_frames`. Confirm the Gazebo world name and pose topic; resolved topic names; robot entity name; TF chain and timestamps; camera/IMU frames; and that command arrays correspond to controller joint ordering. These runtime checks were not run for this documentation task.
