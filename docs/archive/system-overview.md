> Historical snapshot. See the [archive index](index.md) for provenance and current guidance.

# System overview

## Evidence labels

- **Verified** means observed directly in the current workspace files. This checkout's `src/` and `stuff/` trees are ignored by the root Git repository, so their presence here does not prove they will exist in a clean clone.
- **Historical** means stated in the README or prior project notes but not established by this inspection.
- **Unresolved** means source evidence leaves a question that needs runtime or ownership verification.

## Objective

BlendersFC is intended to provide a ROS 2 and Gazebo Sim environment for RoboCup OP3 humanoid soccer development. The checked-in README describes GPU and no-GPU DevPod workflows, simulation, robot control, field and ball visualization. These aims are not all verified as reproducible in a clean checkout.

## Components observed

| Component | Current workspace evidence | Responsibility / ownership |
|---|---|---|
| ROS 2 Jazzy DevContainer | `.devcontainer/Dockerfile` and two JSON definitions | Container image and GPU/no-GPU launch configuration. Repo-owned configuration. |
| `op3_gazebo_ros2` | `src/ROBOTIS-OP3-Simulations/op3_gazebo_ros2` | Gazebo launch, field and ball models, ROS-Gazebo parameter bridge config, rolling-resistance plugin source. In imported ROBOTIS-OP3-Simulations checkout per `repos.repos`. |
| OP3 description and control | `src/ROBOTIS-OP3-Common/op3_description`, `src/ROBOTIS-OP3/*` | Xacro robot model, ROS 2 control tags, manager and control modules. Imported dependencies. |
| `rf_gz_bridge` | `src/ROBOTIS-OP3-Simulations/rf_gz_bridge` | Converts per-joint Robotis Framework `Float64` command topics into a `Float64MultiArray` controller command. Imported with simulation repo. |
| `gazebo_pose_tf` | `src/gazebo_pose_tf` | Custom Gazebo Transport pose subscriber, `map -> base` TF broadcaster, and ball marker publisher. The manifest names its Git repository, but no nested `.git` metadata was observed in this checkout. |
| `soccer_field_viz` | `src/soccer_field_viz` | Custom ROS 2 Python field `MarkerArray` publisher. The manifest names its Git repository, but no nested `.git` metadata was observed in this checkout. |
| `movement_pkg` and `vision_pkg` | `src/movement_pkg`, `src/vision_pkg` | Custom behavior/movement and vision packages. Listed in current `repos.repos`; their code is ignored by the outer repository. |
| `build/`, `install/`, `log/`, Python `__pycache__/` | Present locally, ignored or generated | Build/install/log and bytecode artifacts are generated/local state, not source-of-truth dependencies. Their presence does not prove a current successful build. |
| `stuff/` | Present locally, ignored by Git | Contains model assets, including duplicate soccer assets, and nested Git repos. It is not included by `post-create.sh` as an explicit source dependency. Intended runtime ownership/use is unresolved. |

The manifest `repos.repos` lists imported upstream repositories and branches. It is the provisioning input, not a replacement for tracking this outer repo's own source/manifest state. The current working tree has a pre-existing addition of `vision_pkg` to `repos.repos`; document it as current content, not as proof it is already committed.

## Data flow in the current launch

```mermaid
flowchart LR
  subgraph G[Gazebo Sim]
    W[Robocup SPL field SDF]
    R[OP3 spawned from Xacro]
    B[Soccer ball SDF]
    J[OP3 joint state publisher]
  end
  subgraph ROS[ROS 2]
    P[robot_state_publisher]
    ZB[ros_gz_bridge parameter_bridge]
    RF[rf_gz_bridge_node]
    M[op3_manager and modules]
    PT[gazebo_pose_tf_node<br/>manual launch]
    FV[field_visualizer<br/>manual launch]
    RV[RViz2<br/>manual launch]
  end
  J -->|Gazebo Model / op3_gz_joint_states| ZB
  ZB -->|robotis_op3/joint_states| P
  M -->|per-joint Float64 command topics| RF
  RF -->|Float64MultiArray commands| G
  G -->|Gazebo Transport pose/info| PT
  PT -->|map to base TF; soccer_ball Marker| RV
  FV -->|soccer_field/markers| RV
  P -->|robot_description and articulated TF| RV
```

**Verified from source:** `robot_sim.launch.py` starts Gazebo, the robot and ball spawners, `robot_state_publisher`, `ros_gz_bridge` with `bridge_parameters.yaml`, and `rf_gz_bridge`. The same launch does not start `gazebo_pose_tf`, `soccer_field_viz`, or RViz. The README describes starting these separately. See [ROS-Gazebo integration](../architecture/ros2-gazebo-integration.md) and [visualization](../architecture/visualization.md).

## Source reproducibility and ownership

At inspection time, root Git tracks `.devcontainer/`, `.gitignore`, `README.md`, images, and `repos.repos`; the source, scripts, and model-assets trees are excluded by `.gitignore`. Most directories under `src/` have nested Git metadata matching entries in `repos.repos`; custom package directories `gazebo_pose_tf`, `soccer_field_viz`, `movement_pkg`, and `vision_pkg` did not expose nested `.git` metadata during this inspection. This means their current files may be local imported/copied contents rather than independently verifiable revisions. Do not force-add or alter ignore rules as part of documentation work. Before claiming clean-clone reproducibility, the team must decide how these packages and scripts are versioned and verify an import into a clean workspace.

## Evidence limits

Host inspection on 2026-12-23 found Ubuntu 24.04.5, ROS 2 Jazzy tools, Gazebo Sim 8.16.0, and an empty `devpod list`. This is host evidence only. No active DevPod container or simulation runtime was inspected, so current container package versions, topic publication, model loading, GPU rendering, and end-to-end operation remain unverified.
