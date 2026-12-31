# MJ-ROS-001 — Native MuJoCo ROS 2 velocity adapter

Implemented and validated in the ROS 2 Jazzy DevPod on 2026-12-30. The adapter accepts the existing `geometry_msgs/msg/Twist` interface. It ran at 1.000× paced and 158.44× unpaced without tracing. All three 500-cycle native regressions matched exactly. The existing keyboard node and software passive viewer both passed.

## Architecture and interface

- `op3_mujoco_ros2` lives beside the existing OP3 simulation packages in the nested ROBOTIS-OP3-Simulations checkout. Its launch file invokes the MJ-ENV-001 venv's Python directly. The node checks the interpreter path and logs it with CPython 3.12.3, MuJoCo 4.2.0 and NumPy 2.6.0. It uses the container's ROS Jazzy `rclpy` and message packages. The optional viewer uses GLFW 2.11.1 and Mesa software rendering. The node never imports CvBridge or OpenCV.
- Interactive mode starts at zero. The reliable, depth-one subscription is relative `cmd_vel` by default. It maps `linear.x`, `linear.y` and `angular.z` to body forward, lateral and yaw commands in m/s, m/s and rad/s. It follows the existing external command limits of ±0.20, ±0.15 and ±0.40. Nonzero forward commands below 0.15, combined axes, unused nonzero components, nonfinite inputs and messages received while multiple publishers are discovered are rejected. Invalid input clears the held command. Accepted requests are clipped to the same limits as the existing interface. The default `translation_profile:=walk` then maps that operator range to native inputs that initiate a gait. `translation_profile:=direct` passes accepted linear velocities through. Live yaw has its own `yaw_gain`, bounded from 1.0 to 1.5 and defaulting to 1.5. See the sustained translation check below.
- One thread owns the simulation and services ROS callbacks. A callback records the latest command and its monotonic receipt time. On each policy boundary, the loop applies the command by updating the newest frame's command slots. The native `Walker` owns inference, physics, observation history and fall detection. It keeps five 4 ms physics steps per 20 ms policy cycle, including when the loop runs late. The existing Gazebo arming, ramps, heading hold and cooldown are specific to its controller lifecycle.
- The watchdog uses a monotonic wall-clock lease, 0.35 s by default and configurable from 0.05 to 2.0 s. An expired command selects the native zero input at the next boundary. The actor still executes while the command is zero. Shutdown or window closure ends the loop, and the viewer handle closes before its thread joins.
- Fast mode uses a JSON timeline indexed by zero-based policy cycles. It holds each entry until the next and disables ROS command input and pacing. Scripted values can reproduce the host benchmark's combined turning command and higher forward command. Those fixtures bypass the live Twist envelope. Optional JSON Lines tracing records accepted requests, applied commands, actions, joint positions, base position, torso quaternion, fall status, simulation time and step counts.

## Build and run

Run from the workspace root in Bash after staging MJ-ENV-001. Use the same isolated environment in each terminal that talks to this simulation.

```bash
source /opt/ros/jazzy/setup.bash
colcon build --packages-select op3_mujoco_ros2 --symlink-install
source install/local_setup.bash

unset ROS_LOCALHOST_ONLY
export ROS_DOMAIN_ID=173 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST ROS_STATIC_PEERS=''
ros2 launch op3_mujoco_ros2 velocity_adapter.launch.py namespace:=/mj_adapter
```

The launch arguments are `namespace`, `cmd_vel_topic` (default `cmd_vel`), `command_timeout` (default `0.35`), `gui` (default `false`), `realtime` (default `true`), `translation_profile` (default `walk`), `yaw_gain` (default `1.5`), `runtime_root` (defaults to the workspace-relative MJ-ENV-001 installation), `timeline` and `trace`. Use `gui:=true` with a working X11 display. If launching outside the workspace root, pass an absolute `runtime_root`.

In a second terminal, source the same ROS setup and set the same discovery environment. Run a single command publisher at a time.

```bash
ros2 node info /mj_adapter/op3_mujoco --no-daemon --spin-time 6
ros2 topic pub --rate 20 /mj_adapter/cmd_vel geometry_msgs/msg/Twist '{linear: {x: 0.20}}'
# Press Ctrl+C to stop publishing. The watchdog will select zero.
ros2 run rl_walking_policy op3_keyboard --ros-args -r cmd_vel:=/mj_adapter/cmd_vel
# W/S forward/back, Q/E lateral, A/D yaw, Space zero. Ctrl+C exits the keyboard.
```

Press Ctrl+C in the launch terminal to stop the simulation. The keyboard executable comes from the existing `rl_walking_policy` package. If it is missing from the overlay, build that package with colcon and source the overlay again.

## Validation and performance

The validation harness sets ROS domain 173 and restricts discovery to localhost before starting any ROS processes. It discovers the node and inspects the remapped `/mj_adapter/velocity` Twist subscription with `ros2 node info`. It tests clipped forward, lateral, yaw and explicit zero commands, then verifies nonfinite, combined and below-minimum command rejection. The watchdog selects zero after publishing stops. The same harness drives the unmodified keyboard executable on a pseudoterminal with W, Q, A and Space, and checks commands at the adapter boundary. The headless, keyboard and software-viewer runs all exited cleanly on SIGINT without hitting the fall guard. These initial live checks covered command application and short motions.

```bash
source /opt/ros/jazzy/setup.bash
source install/local_setup.bash
/usr/bin/python3 experiments/MJ-ROS-001/validate.py
```

The standalone and adapter used the same `stand_bent_knees` reset and fixed commands. The native runtime has no random sampling in these runs. Every trial completed exactly 500 policy and 2,500 physics steps, with matching recorded time at every step and final simulator time of 9.999999999999343 s. Maximum absolute differences across all three trials were **0** for all 20 policy actions, all joint positions, base position and torso quaternion. Fall status matched at every cycle.

| Scripted trial `[vx, vy, wz]` | Endpoint XY (m) | Control mean / p95 (ms) | RTF with trace |
|---|---:|---:|---:|
| Forward `[0.40, 0, 0]` | (3.9958, −0.8278) | 0.131 / 0.161 | 117.05× |
| Turn `[0.25, 0, 0.25]` | (0.5827, 1.6786) | 0.134 / 0.162 | 115.45× |
| Zero `[0, 0, 0]` | (−0.0050, 0.00009) | 0.145 / 0.160 | 108.69× |

| Live test | RTF | Control mean / p95 (ms) | Receipt to first consumption mean / p95 (ms) | Max completion lag (ms) |
|---|---:|---:|---:|---:|
| Headless | 1.000× | 0.505 / 0.741 | 8.31 / 15.61 | 1.77 |
| Keyboard | 1.000× | 0.443 / 0.655 | 9.65 / 16.38 | 1.53 |
| Passive viewer | 0.997× | 0.918 / 2.663 | 7.86 / 13.90 | 6.42 |

Control time includes command insertion and the native policy cycle. Receipt latency starts at callback entry and excludes transport time. Completion lag is wall time beyond the scheduled cycle boundary, including computation and viewer synchronization. In the headless live trial, the watchdog selected zero 354.96 ms after the last valid receipt, 4.96 ms after expiry. These are single-run measurements.

The untraced forward fixture reached 158.44× (0.122 ms mean, 0.147 ms p95 control), compared with the separate MJ-ENV-001 native measurement of 162.86×. A second timeline verified command switches at zero-based cycles 25 and 50. Reproduce both checks after the harness has generated the forward fixture.

```bash
out=build/mj-ros-001-validation
ros2 launch op3_mujoco_ros2 velocity_adapter.launch.py namespace:=/mj_adapter \
  realtime:=false timeline:="$out/forward-timeline.json"
printf '%s\n' '{"cycles":100,"commands":[{"cycle":0,"command":[0,0,0]},{"cycle":25,"command":[0.2,0,0]},{"cycle":50,"command":[0,0,0]}]}' > "$out/switch-timeline.json"
ros2 launch op3_mujoco_ros2 velocity_adapter.launch.py namespace:=/mj_adapter \
  realtime:=false timeline:="$out/switch-timeline.json" trace:="$out/switch.jsonl"
```

## Files and limits

- Added `op3_mujoco_ros2/package.xml`, `CMakeLists.txt`, `adapter.py` and `launch/velocity_adapter.launch.py` inside ROBOTIS-OP3-Simulations.
- Added this report, [validation harness](validate.py) and [measured results](results.json). Full per-cycle traces and logs are in `build/mj-ros-001-validation/`. Updated the shared task and progress records. All 89 native payload hashes still verify.
- Validation covers one OP3 in the existing ball-free scene. Exact replay applies to the scripted fixtures. The follow-up below covers three-second lateral commands. Longer gait stability and physical stopping behavior remain outside these trials. The live and fast modes use different command sources and clocks. The system OpenCV stack continues to require the separate system Python environment.

## Follow-up for accepted commands with little motion

The live command limits inherited from Gazebo put the frozen native actor below gait onset. After zero-command settling, sustained input at those limits reproduced the problem in the standalone runner. The ROS playback below then measured displacement along the requested axis during about three seconds of published Twist commands.

| Direction | ROS request (m/s) | Applied `walk` input | `direct` displacement (m) | `walk` displacement (m) |
|---|---:|---:|---:|---:|
| Forward | +0.20 | +0.40 | +0.007 | +1.069 |
| Backward | −0.20 | −0.40 | −0.005 | −0.846 |
| Left | +0.15 | +0.25 | +0.006 | +0.706 |
| Right | −0.15 | −0.25 | −0.007 | −0.803 |

All eight trials accepted explicit zero afterward and exited without a fall. The default live `walk` profile applies forward input +0.40, reverse input −0.35 to −0.40, and lateral input ±0.22 to ±0.25 for lateral requests at or above 0.10 m/s in magnitude. Smaller lateral requests pass through and can produce little visible movement. The profile calibrates gait onset. Use direct mode for literal policy input. The calibration applies only to live translation. The keyboard, watchdog, viewer and all three exact standalone regressions passed again, and all 89 native payload hashes verified.

Restart the adapter with its usual launch command to load the new default. Choose `translation_profile:=direct yaw_gain:=1.0` for uncalibrated live input. Hold the keyboard direction or stream Twist messages during travel so the lease stays fresh.

```bash
source /opt/ros/jazzy/setup.bash
source install/local_setup.bash
/usr/bin/python3 experiments/MJ-ROS-001/validate.py --translation --output build/mj-ros-001-motion
```

[Measured motion results](translation-results.json)

## Follow-up for weak yaw at the keyboard limit

The keyboard publishes ±0.40 rad/s at its default speed and renews an isolated keypress for 0.7 seconds. The existing ROS input envelope clips live yaw to ±0.40 rad/s. The native sweep found that the unscaled limit yielded about 10° from stand during a single key lease and 54–58° over three seconds. Native ±0.60 rad/s achieved about 20° in the first 0.7 seconds and 97–98° over three seconds from stand. Both magnitudes completed tested turns from reset, settled stand and after forward walking, followed by zero, without tripping the fall guard.

The adapter now multiplies validated **live** yaw by `yaw_gain`. The default of 1.5 maps a full keyboard request to ±0.60 rad/s in the actor. `yaw_gain:=1.0` restores literal yaw input. The keyboard still displays the original ±0.40 rad/s request. Isolated A and D taps through the existing keyboard, one test per gain, produced these changes in torso heading while each command was active.

| Gain | A (counterclockwise) | D (clockwise) |
|---|---:|---:|
| 1.0 | +10.1° | −10.2° |
| 1.5 | +19.7° | −21.3° |

Both keyboard runs finished without a fall. Restart the adapter to pick up the gain. Hold A or D for continued turning. Reproduce the tap test after sourcing the workspace overlay.

```bash
/usr/bin/python3 experiments/MJ-ROS-001/validate.py --yaw --output build/mj-ros-001-yaw
```

[Yaw measurements](yaw-results.json)
