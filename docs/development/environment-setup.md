# Environment setup

This guide describes the repository's current DevContainer configuration. It does not establish that a clean checkout can import all source: the root `.gitignore` excludes `src/`, and most source packages are not tracked by the outer repository.

## Prerequisites

**Verified in files:** Ubuntu-based Docker, DevPod CLI, and a Git checkout are assumed by `README.md`. The GPU path additionally expects NVIDIA host drivers and NVIDIA Container Toolkit. The DevContainer Dockerfile starts from `ros:jazzy` and installs ROS-Gazebo, ROS 2 control, Xacro, RViz, colcon, and rosdep packages.

**Not verified:** current minimum Docker/DevPod versions, NVIDIA driver/toolkit compatibility, or a clean host setup.

## Choose a DevContainer

The README documents these commands:

```bash
devpod up . --id blenders \
  --devcontainer-path .devcontainer/devcontainer.json

devpod up . --id blenders-nogpu \
  --devcontainer-path .devcontainer/devcontainer-nogpu.json
```

Use only the command matching the host. The GPU definition mounts `/dev/dri`, X11, and sets `--runtime=nvidia`; no-GPU omits NVIDIA runtime and `/dev/dri`, but still mounts X11 and adds `video`/`render` groups. Both use host networking/PID/IPC, `--privileged`, `ROS_DOMAIN_ID=42`, and localhost discovery. These are the checked-in definitions, not runtime validation.

## Provisioning sequence

`.devcontainer/post-create.sh` runs in the selected workspace directory and performs:

1. `vcs import --skip-existing src < repos.repos`
2. `rosdep update`
3. `sudo apt-get update`
4. `rosdep install --from-paths src --ignore-src -r -y --rosdistro jazzy`

The script does not run `colcon build`. The Dockerfile does not explicitly install `python3-vcstool`, although `post-create.sh` requires the `vcs` command. Availability of `vcs` is therefore an unresolved provisioning dependency unless supplied by the base image or another package.

Important reproducibility concern: `src/` is ignored by root `.gitignore`, and `vcs import` skips existing directories. A successful script run alone cannot prove the tree matches the manifest. Resolve source ownership and verify an import in a clean workspace before calling this reproducible.

## Build and source

No canonical build command is run by provisioning. The project README documents sourcing ROS and the overlay:

```bash
source /opt/ros/jazzy/setup.bash
source install/setup.bash
```

Then build in the DevPod container after dependencies and source are present:

```bash
cd /home/ws  # GPU container; no-GPU uses /home/ws-no-gpu
colcon build
```

This is a general ROS workspace command, not a record that the current checkout builds successfully. Check full colcon output and run relevant package tests. Build directories already present in this checkout are stale/local artifacts and are not proof.

## Verify environment

Inside the selected DevPod session, record actual versions and paths before debugging:

```bash
printf 'ROS_DISTRO=%s\n' "$ROS_DISTRO"
gz sim --version
command -v vcs colcon
git -C /home/ws status --short  # adjust workspace path if needed
```

After sourcing ROS and the overlay, verify package availability with `ros2 pkg prefix op3_gazebo_ros2`, then inspect active topics and TF only while the simulation is running. These runtime checks were not performed for this documentation update.

## Environment variables and paths

Both DevContainer definitions currently set `ROS_DOMAIN_ID=42`, `ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST`, and `DISPLAY` from the host. The GPU workspace target is `/home/ws`; the no-GPU target is `/home/ws-no-gpu`. Historical host paths in prior discussions are not authoritative and are not used here.

For the exact Gazebo resource path, robot/ball launch, and manual visualization workflow, see [simulation architecture](../architecture/simulation-architecture.md) and [visualization](../architecture/visualization.md).
