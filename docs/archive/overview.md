> Historical snapshot. See the [archive index](index.md) for provenance and current guidance.

# Architecture Overview - BlendersFC RoboCup OP3 Simulation

> **Current documentation index:** This file is a retained Phase 1 snapshot. Its original package and architecture descriptions were not all verified against the current workspace and include stale details. Use [system overview](../architecture/system-overview.md), [simulation architecture](../architecture/simulation-architecture.md), [ROS 2/Gazebo integration](../architecture/ros2-gazebo-integration.md), and [visualization](../architecture/visualization.md) as the current repository-inspection record. Historical material below is preserved for context, not as current verification.

**Document Version:** 1.0  
**Last Updated:** December 2026

---

## Repository Structure

### Root Directory
```
/home/ws/
├── .ai/                    # Project metadata and agent tasks
├── build/                  # Compiled packages (colcon output)
├── install/                # Installed package files
├── docs/                   # Architecture and development documentation
├── src/                    # ROS 2 source packages
│   ├── ROBOTIS-OP3/       # Core robot control modules
│   ├── ROBOTIS-OP3-Simulations/  # Gazebo simulation packages
│   ├── ROBOTIS-OP3-Demo/      # Demonstration applications
│   ├── ROBOTIS-OP3-Common/    # Shared resources and launch files
│   └── ... (other packages)
└── workspace.root.xml      # ROS 2 workspace definition
```

### Source Package Locations

| Package | Path | Description |
|---------|------|-------------|
| op3_gazebo_ros2 | `src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2` | Gazebo bridge and simulation |
| op3_manager | `src/ROBOTIS-OP3/op3_manager` | Robot manager core |
| op3_tuning_module | `src/ROBOTIS-OP3/op3_tuning_module` | Tuning parameter management |
| op3_bringup | `src/ROBOTIS-OP3-Demo/op3_bringup` | System bringup configuration |
| op3_demo | `src/ROBOTIS-OP3-Demo/op3_demo` | GUI demonstration |

---

## ROS 2 Packages

### Core Simulation Package: `op3_gazebo_ros2`

**Location:** `src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2`  
**Format:** ROS 2 package format 3  
**Build Type:** ament_cmake

**Key Dependencies:**
```xml
<buildtool_depend>ament_cmake</buildtool_depend>
<depend>ament_lint_auto</depend>
<depend>ament_lint_common</depend>
<depend>robot_state_publisher</depend>
<depend>joint_state_publisher_gui</depend>
```

**Purpose:** Provides ROS 2 bridge between Robot Operating System and Gazebo Sim physics simulation. Includes:
- SDF world model files (RoboCup official field)
- Gazebo-Ros2 communication plugin
- Simulation launcher

### OP3 Manager Package: `op3_manager`

**Location:** `src/ROBOTIS-OP3/op3_manager`  
**Description:** Core robot manager responsible for:
- Initializing OP3 robot controller
- Managing DXL (DirectX Motor Driver) interfaces
- Coordinating with base control and action modules
- Launch simulation environments

### Control Modules

| Module | Description |
|--------|-------------|
| `op3_walking_module` | Walking gait generation and control |
| `op3_online_walking_module` | Online walking with adaptive gain tuning |
| `op3_action_module` | Action frame management and execution |
| `op3_base_module` | Base stabilization and balance control |
| `op3_kinematics_dynamics` | Kinematic/dynamic model calculations |

### Demonstration Packages

| Package | Purpose |
|---------|---------|
| `op3_read_write_demo` | Demonstrates robot state read/write operations |
| `op3_ball_detector` | Camera-based ball detection system |

---

## OP3 Simulation Architecture

### High-Level Data Flow

```
┌─────────────────────────────────────────────────────────────┐
│                    ROS 2 Application Layer                  │
│  ┌────────────────┐    ┌──────────────────┐                │
│  │ op3_manager   │───▶│   Control Modules │                │
│  │ (Simulation)   │    │ (Walking, etc.)   │                │
│  └────────────────┘    └──────────────────┘                │
│                           │                                 │
│                           ▼                                 │
│  ┌────────────────────────────────────────────┐            │
│  │     OP3 Controller (Robotis Framework)      │            │
│  │        - DXL Interface                     │            │
│  │        - Gait Generation                    │            │
│  └────────────────────────────────────────────┘            │
│                           │                                 │
└───────────────────────────┼─────────────────────────────────┘
                            │
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                 Gazebo Simulation Layer                     │
│  ┌──────────────────────────────────────────────────┐       │
│  │              SDF World Model                      │       │
│  │     (robocup09_spl_field / custom field)          │       │
│  └──────────────────────────────────────────────────┘       │
│                           │                                  │
│                        ROS Bridge                          │
└───────────────────────────┼─────────────────────────────────┘
```

### Controller Components

1. **op3_manager** - Orchestrates simulation and initializes robot controller
2. **Walking Module** - Generates gait commands (step, trot, etc.)
3. **Balance Control** - Maintains center of gravity
4. **Action Module** - Manages discrete action frame execution

---

## Gazebo Integration

### SDF World Models

**Location:** `src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/worlds/`

| World File | Description |
|------------|-------------|
| `empty.sdf` | Minimal simulation environment |
| `robocup09_spl_field/model.sdf` | RoboCup 2009 Official Soccer Field |

**Ball Model:**  
- Path: `/src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/robocup_3Dsim_ball/model.sdf`
- Includes detailed ball physics for collision detection

### Gazebo-Ros2 Communication

**Launch Configuration:**
- `-s` argument required for headless simulation start
- Custom `gui_config.yaml` paths for configuration files
- Simulation must run with appropriate ROS 2 Jazzy environment

**Plugin Integration:**
- `robot_state_publisher` provides robot state to Gazebo
- `joint_state_publisher_gui` enables visual joint control in simulation

---

## Technical Stack

| Technology | Version/Type | Purpose |
|------------|--------------|---------|
| ROS 2 | Jazzy (Humble successor) | Robot Operating System |
| Physics Engine | Gazebo Sim | 3D physics simulation |
| Build Tool | colcon | ROS 2 package build system |
| C++ Compiler | GCC-based | Source compilation |

---

## Notes on Implementation Details

1. **C++ Include Workaround:** Some source files require `#include <cv_bridge/cv_bridge.hpp>` instead of standard `.h` header includes for compilation in the target DevPod environment.

2. **Configuration Files:**  
   - Tuning parameters stored in YAML format under `/data/` and `/config/` directories
   - Common patterns: `balance_gain.yaml`, `joint_feedback_gain.yaml`

3. **Development Environment:**  
   - Primary target is DevPod container (Ubuntu 24.04, ROS 2 Jazzy)
   - Host environment may have different package versions than container

---

*This document is a living record of the verified architecture. Updates should reference changes in package.xml dependencies or launch file modifications.*

## Pretrained OP3 walking

[Deployment and joint mapping](../architecture/rl-walking-policy.md) · [Operation and diagnostics](../architecture/rl-walking-operations.md) · [Experiment record](../architecture/rl-walking-evidence/README.md)
