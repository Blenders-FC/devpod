> Historical snapshot. See the [archive index](index.md) for provenance and current guidance.

# Development Environment Guide - BlendersFC RoboCup OP3 Simulation

> **Current documentation index:** This file is a retained Phase 1 snapshot. Some historical commands, paths, package spellings, and workarounds below do not match current source/config or have not been tested. Use [environment setup](../development/environment-setup.md), [GPU and no-GPU](../development/gpu-and-no-gpu.md), and [known issues](../development/known-issues.md) for the current evidence-based account. Do not run old cleanup or source-edit instructions without independently reviewing the effect.

**Document Version:** 1.0  
**Last Updated:** December 2026

---

## Overview

This guide documents the development environment configuration for the BlendersFC RoboCup OP3 simulation project. All development should be performed within the DevPod container to ensure consistent package versions and dependencies.

---

## Container Environment

### Base Image
- **Docker Image**: `ros:jazzy` (Ubuntu 24.04 with ROS 2 Jazzy)
- **Workspace Root**: `/home/ws`

### Key Configuration Variables
| Variable | Value | Description |
|----------|-------|-------------|
| `$ROS_AUTOMATIC_DISCOVERY_RANGE` | `LOCALHOST` | Limit ROS 2 service discovery to localhost |
| `$ROS_DOMAIN_ID` | `42` | ROS 2 domain ID for multi-ros setup |

### Environment Variables (DevPod Container)
```bash
export SHELL="/bin/bash"
export DISPLAY="${localEnv:DISPLAY}"
export ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST"
export ROS_DOMAIN_ID="42"
```

---

## Software Dependencies

### ROS 2 Distribution
- **ROS 2**: Jazzy (Ubuntu 24.04)
- **Package Manager**: `rosdep` with standard ROS packages

### Gazebo Packages
| Package | Source | Purpose |
|---------|--------|---------|
| ros-jazzy-ros-gz | ROS Official | Gazebo ROS integration |
| ros-jazzy-gz-ros2-control | ROS Official | Control interfaces for ROS 2 |
| ros-jazgy-ros2-control | ROS Official | Control implementation |
| ros-jazzy-ros2-controllers | ROS Official | Hardware controllers |
| ros-jazzy-controller-manager | ROS Official | Controller manager |
| ros-jazzy-joint-state-broadcaster | ROS Official | Joint state publication |
| ros-jazzy-joint-trajectory-controller | ROS Official | Trajectory control |

### Development Tools
- `git`, `wget`, `curl` - Package management and cloning
- `python3-colcon-common-exte*` - Colcon build system
- `python3-rosdep` - ROS package dependency manager
- `ros-jazzy-xacro` - URDF/XACRO model definition

---

## Development Container Setup

### 1. Start DevPod Container
```bash
# Run the DevPod container with GPU support for Gazebo rendering
docker run --rm \
  --net=host \
  --pid=host \
  --ipc=host \
  --privileged \
  --runtime=nvidia \
  --name=blenders \
  -e DISPLAY="${localEnv:DISPLAY}" \
  /home/ws/.devcontainer/Dockerfile
```

### 2. Verify ROS 2 Environment Inside Container
```bash
# Source ROS 2 setup
source /opt/ros/jazzy/setup.bash

# Check ROS version
ros2 demo --version

# Check Gazebo plugin packages
ros2 pkg list ros-gz | head -20
```

### 3. Build Workspace Dependencies
```bash
# Initialize and update rosdep
rosdep init || true
rosdep update

# Install all dependencies with rosdep resolve and install
rosdep install --from-paths -r -y \
    /home/ws/src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/package.xml \
    /home/ws/src/ROBOTIS-OP3-Demo/op3_bringup/package.xml \
    /home/ws/src/ROBOTIS-OP3-Demo/op3_demo/package.xml \
    /home/ws/src/ROBOTIS-OP3-op3_base_module/package.xml \
    /home/ws/src/ROBOTIS-OP3-op3_balance_control/package.xml \
    /home/ws/src/ROBOTIS-OP3-op3_manager/package.xml

# Build all packages with colcon
colcon build --packages-select \
    op3_gazebo_ros2 \
    op3_bringup \
    op3_demo \
    op3_balance_control \
    op3_manager \
    op3_base_module
```

---

## Gazebo Simulation Environment

### Headless Mode Configuration
Gazebo Sim requires the `-s` flag for headless mode and custom configuration.

### SDF World Files
| File | Location | Description |
|------|----------|-------------|
| `robocup09_spl_field/model.sdf` | `src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/worlds/robocup09_spl_field/` | Official RoboCup 2009 Soccer field |
| `model-1_4.sdf` | `src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/worlds/robocup09_spl_field/` | Reduced resolution (1:4) variant |

### Launching Simulation with Custom GUI Config

```bash
# Example launch configuration for headless mode with custom GUI config
roslaunch op3_gazebo_ros2 robot_sim.launch.py \
    _world_name:=robocup09_spl_field \
    --ros-args --params-file /home/ws/configs/gazebo/gui_config.yaml

# Note: gui_config.yaml should contain the path to custom GUI configuration
```

### Known Constraints and Workarounds
1. **Include Header Fix**: Use `#include <cv_bridge/cv_bridge.hpp>` instead of `.h` headers in C++ files that include cv_bridge.
2. **Gazebo Headless Flag**: Always use `-s` flag when launching Gazebo Sim from ROS 2 without a display.
3. **Display Configuration**: Set custom GUI config via `gui_config.yaml` to control rendering options in headless mode.

---

## Build and Launch Verification Commands

### Check Package Compilation Status
```bash
# List built packages
cat /home/ws/build/*.log | grep -E "Successfully compiled|failed"

# Check for errors in build log
tail -100 /home/ws/build/some_package.log
```

### Verify ROS 2 Launch Files
```bash
# List launch files across packages
find /home/ws/src -name "*.launch.py"

# View specific launch file
cat /home/ws/src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/launch/robot_sim.launch.py
```

### Verify Gazebo SDF Files
```bash
# Check SDF syntax using gazebo simulator (if available)
gazebo sim --sdf=/home/ws/src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/worlds/robocup09_spl_field/model.sdf

# Verify world structure manually
xzdump < file.sdf | grep -E "<world|<model|<link|<joint"
```

---

## Troubleshooting Common Issues

### Issue: Package Build Fails
**Symptoms**: Colcon build fails with missing dependencies
**Solution**:
```bash
# Reinstall dependencies
rosdep install --from-paths -r -y <package.xml>

# Check for version conflicts
rosdep resolve /home/ws/src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2/package.xml
```

### Issue: Gazebo Model Won't Load
**Symptoms**: SDF file fails to load in simulation
**Solution**:
```bash
# Verify SDF structure
head -50 model.sdf | grep -E "<model|<world|path="

# Check model references
grep -E "plugin:=|name:=" model.sdf | head -20
```

### Issue: cv_bridge Include Error
**Error**: `fatal error: cv_bridge.h: No such file or directory`
**Solution**: Use full namespace include:
```cpp
#include <cv_bridge/cv_bridge.hpp>
```

---

## Git and Version Control

### Current Branch Status
```bash
git status --short
git branch -a
```

### Repository Structure (Git Rules)
- Never reset, rebase, or force-push without explicit permission
- Keep changes focused and reviewable
- Always inspect git status before modifying files
- Do not commit automatically

---

## References

- `.devcontainer/devcontainer.json` - VS Code DevContainer configuration
- `.devcontainer/Dockerfile` - Container build script
- `docs/architecture/overview.md` - Repository architecture overview
- [ROS 2 Jazzy Documentation](https://docs.ros.org/jazzy/)
- [Gazebo Sim Documentation](https://gazebosim.org/docs)

---
