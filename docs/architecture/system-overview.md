# System overview

BlendersFC uses a virtual OP3 to develop the pieces needed for robot soccer. A movement request leads to joint targets, motors or a physics engine act on those targets, and measurements return to the controller. A simulator makes it possible to repeat a test and inspect what changes when, for example, the same joint request is applied to a different model of a motor.

## Physical OP3 and its models

The physical robot has a torso, two articulated legs, two arms and a moving head. Its 20 DYNAMIXEL servos drive the hinges. An onboard computer runs robot software, OpenCR exposes body sensors and low-level hardware functions, and a head camera provides images. The ROS hardware configuration lists the servo IDs and OpenCR on a serial bus. In simulation, model files describe the robot’s shapes, joint axes, masses and sensors. The relationship between those model files and the real robot must be checked before using simulation results to predict hardware behavior. [ROBOTIS OP3 introduction](https://github.com/ROBOTIS-GIT/emanual/blob/master/docs/en/platform/op3/introduction.md) · [Hardware configuration](../../src/ROBOTIS-OP3/op3_manager/config/OP3.robot)

## Movement and feedback

```mermaid
flowchart LR
  K["Keyboard or scripted velocity"] --> G["Gazebo walking node"]
  K --> M["MuJoCo velocity adapter"]
  C["Classic OP3 manager"] --> B["Robotis joint bridge"]
  B --> GP["Gazebo robot and position controller"]
  G -->|"20 joint-angle targets"| GP
  GP -->|"Joint states, IMU and clock via bridge"| G
  M -->|"Command at a control boundary"| MP["Native Walker and MuJoCo physics"]
  MP -->|"Onboard model sensors"| MP
  MP -->|"Measured state and clock"| M
  GP --> V["ROS state and visualization"]
  M --> V
  H["Hardware manager and Robotis Framework"] <-->|"DYNAMIXEL serial bus"| R["Physical servos and OpenCR"]
```

- **Gazebo Sim** models the OP3, ground, soccer field and ball. With the classic manager, Robotis per-joint commands go through `rf_gz_bridge`. With the walking policy, a separate ROS node owns the full joint-target array and the RF bridge is disabled. Gazebo state crosses into ROS through `ros_gz_bridge`. The field placement tools use Gazebo Transport directly. [Gazebo architecture](simulation-architecture.md) · [ROS integration](ros2-gazebo-integration.md)
- **Native MuJoCo** runs the policy and physics in one loop in a pinned environment. The ROS adapter consumes velocity requests and exposes joint state, inertial measurements and simulation time. A separate ROS process turns those joint measurements into links for visualization. The native launch defaults to one OP3 on a plane and can also load a marked soccer field with a physical ball and reset services. [MuJoCo subsystem](mujoco.md)
- **Hardware** has a separate driver and control path. Sharing a joint name or ROS message type helps integration, while timing, motor limits, gains, sensors and safety still differ. The walking experiments use a pretrained policy and cover simulation. [Hardware and higher-level software](op3-stack.md)

ROS 2 programs are called nodes. They publish and subscribe to typed streams called topics. Services handle requests such as “place the ball here.” Inspect the selected launch and its namespace for final topic names. Development, dependencies and package ownership are documented in the [environment setup](../development/environment-setup.md) and [subsystem directory](overview.md).

## Where measurements are expressed

Body motion commands use X forward, Y left, Z up and positive yaw counterclockwise viewed from above. Joint axes are local to the joint model and may differ between left and right legs. The ROS description attaches `base` to `body_link` and uses transforms, or TF, to locate the robot’s links. A separate Gazebo visualization node can supply `map → base` from Gazebo model pose under world and entity assumptions. MuJoCo currently publishes the internal tree without a global transform. Camera optical axes and the Gazebo camera mount frame also differ. [Frames and kinematics](../theory/README.md#1-frames-and-kinematics) · [Gazebo frame contracts](ros2-gazebo-integration.md#robot-pose-and-tf) · [Native frame checks](../../experiments/MJ-ROS-002/MJ-ROS-002.md#tf-and-kinematics)

## What is available

The [capability table](../project/roadmap.md) labels implemented and experimental components, identifies the scope of reported tests, and lists planned work. Follow the [technical system map](overview.md) for component entry points, the [research index](../research/README.md) for measured results, and the [decisions](../decisions/README.md) for design trade-offs.
