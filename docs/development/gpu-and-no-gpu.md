# GPU and no-GPU environments

## Configuration comparison

| Feature | GPU DevContainer | No-GPU DevContainer | Evidence |
|---|---|---|---|
| JSON definition | `.devcontainer/devcontainer.json` | `.devcontainer/devcontainer-nogpu.json` | Verified |
| Workspace target | `/home/ws` | `/home/ws-no-gpu` | Verified |
| NVIDIA runtime | `--runtime=nvidia` | Not configured | Verified |
| `/dev/dri` bind mount | Yes | No | Verified |
| X11 socket mount | Yes | Yes | Verified |
| Added device groups | Dockerfile adds GIDs 44/992 to build user; no `--group-add` in GPU runArgs | `--group-add=44` and `--group-add=992` | Verified configuration; actual identity/device access unverified |
| DevPod workspace separation | Separate README IDs | Separate README IDs | Historical procedure and config support separate targets; no active workspaces found in host `devpod list` |

Both definitions share one Dockerfile, ROS Jazzy base, ROS domain 42, localhost discovery, host network/PID/IPC, and privileged mode. Both execute the same post-create script. They do not independently pin package versions or source revisions.

## GPU path

The GPU definition requests NVIDIA runtime, mounts `/dev/dri`, and forwards the host display. The README historically reports an RTX 3060 Laptop GPU and successful use of `runtime: nvidia`; this hardware/behavior was not verified for this task. The current host has `gz sim` 8.16.0, but that is not a DevPod version.

The README's older claim that `docker --gpus all` failed is historical and is not a test of the current `runtime: nvidia` configuration. Confirm actual GPU access in the active container before relying on it.

## No-GPU path

The no-GPU definition does not request NVIDIA runtime or map `/dev/dri`; it adds GIDs 44 (`video`) and 992 (`render`) and keeps an X11 socket mount. Those groups match the previously observed host values, but Docker build-time membership or `--group-add` does not establish that a DevPod SSH process can open a host render node or authenticate to X11.

## Known rendering history

EGL initialization, OpenGL 3.3, `/dev/dri/card1` and `renderD128` permissions, SSH session group membership, `glxinfo` authorization, and headless rendering failures were reported in earlier development discussions/README context. These are **historical**, not proven current symptoms or fixes. No current no-GPU rendering solution was found in the repository. See [known issues](known-issues.md).

## Validation for each environment

Run inside each actual DevPod workspace and record results separately:

- Confirm ROS distribution and `gz sim --version`.
- Confirm source import and package versions/revisions.
- For GPU: inspect NVIDIA device/runtime visibility and launch the actual rendering client.
- For no-GPU: inspect device nodes, effective group membership, X authorization, OpenGL renderer, then test Gazebo with supported software/headless mode.
- Verify ROS-Gazebo topics and TF only after a successful launch.

No active DevPod sessions were listed during this task; these checks were not performed.
