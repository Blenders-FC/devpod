# Set up the development environment

Install Git, Docker and DevPod CLI on the Ubuntu host. The primary GPU configuration also expects working NVIDIA drivers and NVIDIA Container Toolkit. Use the selected DevPod for ROS build, package installation and simulation commands. [Docker installation](https://docs.docker.com/engine/install/ubuntu/) · [DevPod](https://devpod.sh/) · [NVIDIA Container Toolkit](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html)

## Start DevPod

From the host terminal, select the Docker provider and clone the workspace if needed.

```bash
devpod provider add docker
git clone https://github.com/Blenders-FC/devpod.git
cd devpod
```

Run the command for the required target.

```bash
devpod up . --id blenders --devcontainer-path .devcontainer/devcontainer.json
# For the no-GPU target instead
devpod up . --id blenders-nogpu --devcontainer-path .devcontainer/devcontainer-nogpu.json
```

Open the workspace with the editor or SSH connection reported by DevPod. In a Bash terminal there, use `/home/ws` for GPU or `/home/ws-no-gpu` for no-GPU. Check `printf '%s\n' "$ROS_DISTRO"`, `gz sim --version` and `command -v vcs colcon`. The [container definitions](../../.devcontainer/) own the actual launch parameters. The [GPU comparison](gpu-and-no-gpu.md) covers target-specific rendering prerequisites and tests.

## Source ownership and reproduction

The [provisioning script](../../.devcontainer/post-create.sh) imports [repos.repos](../../repos.repos) with `vcs import --skip-existing`, updates rosdep and installs Jazzy dependencies. Build is a separate step. The outer Git repository tracks the workspace infrastructure and docs. At the DOCS-001 baseline it tracked no source under `src/`. The current [.gitignore](../../.gitignore) exposes selected local packages, and imported checkouts have independent Git history. The manifest uses branch names. It cannot recover local patches, scripts, the checkout of `rl_walking_policy`, or native simulation artifacts by itself.

Before reproducing a run, compare actual nested Git revisions and working trees with the experiment records. Confirm ownership and revisions for workspace-only packages before moving or publishing them. Native MuJoCo additionally needs the [pinned runtime and migration procedure](../../experiments/MJ-ENV-001/MJ-ENV-001.md). Clean-clone reproducibility and no-GPU rendering remain open. [Known issues](known-issues.md)

## Build and source

After verifying the required sources and dependencies, build in Bash from the workspace root. For a first build of the walking path use the package-scoped command below. Later experiment guides sometimes use `--packages-select` with an existing dependency overlay.

```bash
source /opt/ros/jazzy/setup.bash
colcon build --packages-up-to rl_walking_policy op3_gazebo_ros2
source install/setup.bash
ros2 pkg prefix op3_gazebo_ros2
```

Source ROS and the install overlay again in new terminals. Inspect the build summary and run relevant tests for changed packages, typically `colcon test --packages-select PACKAGE` followed by `colcon test-result --verbose`. When an old CMake cache names a different absolute workspace path, use fresh colcon build and install bases to avoid reusing it. For memory pressure, colcon supports the sequential executor. These setup and build steps were reviewed against project configuration during DOCS-001. A clean build was outside its documentation-only validation.

Continue to the [first simulation](../getting-started/first-simulation.md), the [Gazebo runbook](../architecture/rl-walking-operations.md), or [native MuJoCo setup](../architecture/mujoco.md).
