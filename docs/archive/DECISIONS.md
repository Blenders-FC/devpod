> Historical snapshot. See the [archive index](index.md) for provenance and current guidance.

# Technical Decisions - BlendersFC RoboCup OP3 Simulation

**Document Version**: 1.0  
**Last Updated**: December 22, 2026

---

## Decision Table

| ID | Date | Status |
|----|------|--------|
| DEV-001 | Dec 22, 2026 | Active |
| DEV-002 | Dec 22, 2026 | Active |
| DEV-003 | Dec 22, 2026 | Active |
| DEV-004 | Dec 22, 2026 | Active |
| DEV-005 | Dec 22, 2026 | Active |

---

## Decision 1: DevPod Container Target

**ID**: DEV-001  
**Date**: December 22, 2026  
**Context**: The project requires consistent package versions and dependencies across the development environment for ROS 2 Jazzy and Gazebo Sim simulation. Host system variability may cause build inconsistencies.

**Decision**: Develop within DevPod container with:
- Base Image: `ros:jazzy` (Ubuntu 24.04)
- ROS 2 Distribution: Jazzy (Rolling release)
- Gazebo Plugin: Gazebo Sim

**Alternatives Considered**:
1. Native host development (rejected - version conflicts possible)
2. Docker with custom base images (rejected - DevPod provides consistency)
3. Virtual machines (rejected - overhead vs. benefit ratio)

**Consequences**:
- All build commands must execute within container
- Package versions are guaranteed consistent across builds
- Reduced CI/CD complexity through single development environment
- DevPod configuration files: `.devcontainer/Dockerfile`, `.devcontainer/devcontainer.json`

---

## Decision 2: Build Command Standardization

**ID**: DEV-002  
**Date**: December 22, 2026  
**Context**: Multiple ROS 2 packages exist in `/home/ws/src/` directory. A standardized build command ensures reproducible compilation and dependency resolution.

**Decision**: Use `colcon build` as the standard build command within DevPod container:
```bash
cd /home/ws
source /opt/ros/jazzy/setup.bash
colcon build --packages-select <package-name>
```

**Alternatives Considered**:
1. Manual compilation per package (rejected - error-prone)
2. Custom make files per package (rejected - complexity increase)
3. ROS 2 `wsdep` (deprecated, rejected - colcon is current standard)

**Consequences**:
- Single command for all packages
- Automated dependency resolution
- Consistent build artifacts across builds
- Build output stored in `/home/ws/build/` directory

---

## Decision 3: ROS Discovery Scope

**ID**: DEV-003  
**Date**: December 22, 2026  
**Context**: Multi-ROS setup exists with different nodes and domains. Unbounded service discovery may cause connection issues and performance degradation.

**Decision**: Limit ROS 2 automatic service discovery to localhost only:
```bash
export ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST"
```

**Alternatives Considered**:
1. Default discovery range (rejected - unnecessary network overhead)
2. Custom mesh discovery configuration (rejected - unnecessary complexity)
3. Manual service registry (rejected - maintenance burden)

**Consequences**:
- Reduced network traffic for ROS 2 DDS discovery
- Predictable connection behavior
- Simpler debugging and troubleshooting
- Compatible with existing multi-domain setup via domain ID

---

## Decision 4: Domain Isolation Strategy

**ID**: DEV-004  
**Date**: December 22, 2026  
**Context**: Project requires support for multiple ROS 2 instances running concurrently without interference. ROS 2 domain IDs provide namespace isolation between communication channels.

**Decision**: Use domain ID 42 for all project ROS 2 instances:
```bash
export ROS_DOMAIN_ID="42"
```

**Alternatives Considered**:
1. Single domain (rejected - conflicts in multi-node setups)
2. Dynamic domain assignment (rejected - unpredictable behavior)
3. Separate ROS 2 installations (rejected - resource overhead)

**Consequences**:
- Clear namespace isolation between project nodes
- No name collisions with other system ROS instances
- Predictable inter-process communication patterns
- Easier to identify traffic belonging to the simulation

---

## Decision 5: Development Workflow

**ID**: DEV-005  
**Date**: December 22, 2026  
**Context**: The project uses both DevPod container and host system. Understanding when commands should run where prevents environment mismatches and build failures.

**Decision**: 
1. **Development-only operations**: Always execute within DevPod container
   - Build commands (`colcon build`)
   - Package installations
   - Launch simulation nodes

2. **Host operations**: Execute directly on host system
   - File exploration and inspection
   - Documentation review
   - Non-destructive configuration checks

3. **Shared resources**: Verify consistency before cross-environment operations
   - Package.xml dependencies
   - Launch file paths
   - Configuration file formats

**Alternatives Considered**:
1. Full containerization (rejected - DevPod already provides needed isolation)
2. No development restrictions (rejected - version conflicts cause bugs)
3. Hybrid workflow without clear boundaries (rejected - inconsistent behavior)

**Consequences**:
- Clear rules for command execution location
- Reduced "it works on my machine" incidents
- Consistent test environments between developers
- Focused documentation in `docs/development/environment.md`

---

## Implementation Files

### DevPod Configuration
| File | Purpose | Status |
|------|---------|--------|
| `.devcontainer/Dockerfile` | Container image definition | Active |
| `.devcontainer/devcontainer.json` | DevPod workspace settings | Active |

### Documentation Generated
| File | Purpose | Status |
|------|---------|--------|
| `docs/architecture/overview.md` | Repository structure and architecture | Created |
| `docs/development/environment.md` | Development environment setup guide | Created |
| `.ai/DECISIONS.md` | Architectural decision records | Created |
| `.ai/CURRENT_TASK.md` | Task definition (in progress) | Updated |
| `.ai/PROGRESS.md` | Development progress tracker | Updated |
| `.ai/NEXT_STEPS.md` | Pending tasks documentation | Updated |

---

## Verification

All architectural decisions have been verified against:
1. Actual package structure in `/home/ws/src/`
2. DevPod container configuration files
3. Existing launch and configuration files
4. Build system requirements documented in source code comments

**Phase 1 Status**: Complete ✓
## RL-WALK-001 — Gate policy activation on contract verification

**Status**: Adopted for investigation  
**Date**: 2026-12-23

Do not send policy outputs to the existing Gazebo controller until checkpoint actuator ordering/default pose and the exact reference observation construction are inspected and mapped to this OP3 description. Existing configured joint order and position command types make integration plausible but do not prove semantic compatibility. This avoids silently sending correctly dimensioned but incorrectly ordered or framed values. Revisit after acquiring the reference source/checkpoint and verifying live ROS/Gazebo interfaces.


---

## Decision 6: Use Existing Empty World for First Policy Stability Work

**ID**: RL-WALK-001-DEC-01  
**Date**: December 23, 2026  
**Status**: Active for initial deployment diagnosis

**Context**: Field geometry and field-model contacts could confound policy/dynamics investigation. The policy's immediate milestone is walking the existing OP3 model, and the project already has `op3_gazebo_ros2/worlds/empty.sdf`.

**Decision**: Keep the existing OP3 model and use the existing `empty.sdf` as the default world for the policy launch. Give the ground plane explicit friction and contact settings matching the configured OP3 foot contact values, then assess the policy there before returning to field-world trials.

**Consequences**: This isolates the initial experiment from soccer-field geometry while preserving the existing Gazebo/control architecture. It does not make Gazebo dynamics equivalent to MuJoCo and does not establish walking reliability. Observed runs remain variable; record each outcome.

## Decision 7: Require Measured Pose Convergence Before Policy Activation

**ID**: RL-WALK-001-DEC-02  
**Date**: December 23, 2026  
**Status**: Active, under evaluation

**Context**: Trials sometimes entered inference with a large joint-target error from the checkpoint default pose (up to about 1.13 rad), confounding gait comparisons.

**Decision**: Ramp the existing robot toward the checkpoint default pose and require the measured maximum joint error to remain within 0.08 rad for 0.5 seconds before starting inference; stop safely if convergence times out.

**Consequences**: Observed first policy-step joint error fell to about 0.0004–0.0005 rad. This removes a startup-state discrepancy but does not guarantee gait stability: a gated 0.30 command trial still fell at about 3.36 seconds, and gated 0.20 showed substantial heading drift. Keep evaluating against repeated trials.

## RL-WALK-001 — Policy command ownership and position response

Use the existing 20-joint position controller directly for PPO. The policy launch disables the RF bridge so each control update receives one complete action. Pair the 50 Hz IMU with joint states by simulation timestamp. Use the measured quiet stand gate and gain 0.015 for this launch based on repeated empty-world trials. General simulation retains the original RF command path. Trial and comparison data are recorded in the deployment guide.

## RL-WALK-001 — Straight forward path in simulation, 2026-12-24

Latch the robot pose after settling and before inference. Use the existing joystick command channels for bounded lateral and heading correction, with ground-truth simulated odometry enabled only by the policy launch. Keep checkpoint input dimensions and joint-command semantics intact. Measure peak and RMS perpendicular error across the recorded model poses in addition to endpoint displacement. The ordinary robot simulation can run without the odometry plugin.

## Relative heading from the body IMU (supersedes simulated odometry feedback)

For future real-robot portability, use the body IMU orientation already required by the actor. Capture yaw after settling, apply wrapped heading feedback to the joystick yaw rate and leave translational requests unchanged. Gazebo pose data serves only offline evaluation. Without an independent translation estimate, sideways slip remains unobserved.

2026-12-26 — RL-TELEOP-001 uses an opt-in Twist receiver with independent wall-clock leases and the existing stand gate, IMU heading correction and cooldown. Only positive forward speeds 0.15–0.20 m/s are enabled for operators. Training support for a command slot does not establish repeatable directional locomotion in this simulator. See docs/architecture/op3-keyboard.md for alternatives, test evidence and limitations.

RL-AXES-001: accept bounded single-axis lateral and yaw requests in simulation. Forward heading hold yields to operator direction changes and reacquires the current heading on return to pure forward motion. See docs/architecture/op3-keyboard.md.

## MJ-ROS-001 — Native simulation ownership and command clocks

Keep the ROS adapter separate from the validated native runtime. Launch the adapter with the MJ-ENV-001 venv interpreter and let one loop own all MuJoCo state. Live Twist uses a monotonic wall lease and paced boundaries. Deterministic replay uses an explicit simulation-cycle timeline with ROS command input disabled. Leave image conversion in the existing system Python process. [Implementation and measurements](../../experiments/MJ-ROS-001/MJ-ROS-001.md)

The MJ-ROS-001 motion follow-up defaults live translation to measured gait-onset inputs while retaining the existing Twist validation envelope. Keep a direct profile for literal policy inputs. Zero, yaw and scripted runs carry their requested values. [Comparison](../../experiments/MJ-ROS-001/MJ-ROS-001.md#follow-up-for-accepted-commands-with-little-motion)

## MJ-ROS-002 — Publication snapshots and frame ownership

Publish measured hinges and simulation time after each control boundary. Compute current IMU readings on an independent integration-state snapshot because the native Euler-derived sensors precede the most recent integration. Run the existing URDF state publisher as the single internal TF owner and use the coincident `body_link` IMU frame. [Sampling and frame verification](../../experiments/MJ-ROS-002/MJ-ROS-002.md)
