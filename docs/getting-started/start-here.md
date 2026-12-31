# Start Here

A ROBOTIS OP3 is a small two-legged robot with motor-driven joints, a camera and a sensor that measures body motion. BlendersFC uses virtual OP3 robots to develop and test pieces of robot soccer. A simulator calculates how the robot falls, walks or contacts the ground. It lets you observe the effects of changes before considering a physical robot.

Try a simple mental model. You ask the OP3 to walk forward. A controller receives that request and reads how the body and joints are moving. It repeatedly sends new target angles to the joints. The simulator applies motor and contact forces and reports the resulting motion. A forward request is a goal in metres per second. Actual speed depends on the gait, actuator response and floor.

There are two starting points. Use **Gazebo** to explore the field, ball and classic OP3 software, or to run the walking policy on an empty plane. Use **native MuJoCo** for the measured ball-free walking baseline and its ROS 2 interface. ROS 2 lets separate programs exchange commands and sensor readings. You can read the architecture without installing either simulator.

- **Read next.** [System overview](../architecture/system-overview.md) → [glossary](../glossary.md) → [robotics foundations](../theory/README.md).
- **Try it.** Install Git, Docker and DevPod as described in [environment setup](../development/environment-setup.md), then follow [first simulation](first-simulation.md). The supplied commands use Bash. A terminal runs text commands and `cd` changes its working directory. Use separate terminals when asked to keep a program running.
- **Check what has been demonstrated.** [Capabilities and next milestones](../project/roadmap.md) · [research records](../research/README.md).
