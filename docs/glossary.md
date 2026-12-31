# Glossary

| Term | Meaning |
|---|---|
| Actuator | A device or simulated mechanism that drives a joint. DYNAMIXEL is the OP3 servo family. |
| Actor / policy | A mapping from observed values to actions. Here a pretrained actor produces joint-angle targets. |
| Checkpoint | Saved model weights and associated values such as observation normalization and nominal joint angles. |
| Controller | Code that converts a target or measurement error into a command such as joint velocity or torque. |
| DevPod / DevContainer | DevPod starts a reproducible development environment from a DevContainer definition. The image and source still need version records for exact replay. |
| Frame / TF | A coordinate system attached to something such as a body or world. ROS tf2 gives relationships between frames over time. |
| IMU / OpenCR | Inertial measurement unit. OpenCR is an OP3 board that provides sensor and low-level hardware services. |
| Joint / DOF | A connection that permits motion between links. One degree of freedom (DOF) is one independent motion coordinate. |
| Node / topic / service | A ROS participant, a stream of typed messages, and a typed request–response interface, respectively. |
| QoS / DDS | Quality of Service settings control delivery behavior. Data Distribution Service is middleware used by ROS 2 implementations. |
| Overlay / colcon | A built workspace layered over a ROS installation. Colcon builds and tests workspace packages. |
| PPO / RL | Proximal Policy Optimization is a reinforcement learning method used to train a policy from interaction and reward. This workspace runs inference from imported weights. |
| RViz | ROS visualization tool. Displays received state and graphics. |
| SDF / URDF / Xacro / MJCF | Gazebo scene/model format, ROS robot description format, its macro preprocessor here, and MuJoCo model format. |
| Simulation time / lease | Physics model time advanced by steps, and a time-limited authorization to act on a recently received command. Live velocity leases use monotonic elapsed wall time. |
| Twist | ROS message with linear velocity (m/s) and angular velocity (rad/s). The walking adapters accept horizontal translation and yaw under defined bounds. |
| Yaw | Heading rotation around the vertical axis. Positive yaw is counterclockwise seen from above when Z points up. |
