# OP3 keyboard walking in Gazebo

## Run in the DevPod

Use a fresh ROS domain and Gazebo partition in **both** terminals. Start with the empty world. The position controller must have exactly one actuator command source.

```bash
cd /home/ws
source /opt/ros/jazzy/setup.bash
colcon build --packages-select op3_description op3_gazebo_ros2 rl_walking_policy
source install/setup.bash
export ROS_DOMAIN_ID=83 GZ_PARTITION=op3_keyboard
# Once, if the baseline checkpoint is missing
ros2 run rl_walking_policy download_op3_walk_policy
ros2 launch rl_walking_policy policy_sim.launch.py external_commands:=true
```

Second terminal, after sourcing the same overlay and exporting the same domain and partition:

```bash
ros2 run rl_walking_policy op3_keyboard --ros-args --params-file \
  "$(ros2 pkg prefix --share rl_walking_policy)/config/keyboard.yaml"
```

Wait for READY with keys released. Hold W, use +/- to change the selected speed, and press Space to start cooldown. Release W until READY before restarting. Ctrl+C exits the keyboard. Wait for cooldown and stand convergence before shutting down the simulation. If a fault terminates the policy, end the simulation and relaunch with an upright model.

For autonomous regression omit external_commands and pass duration:=12.0. For separate processes, start the simulation as below and add start_simulation:=false to the policy launch.

```bash
OP3_SIM_POSITION_GAIN=0.015 ros2 launch op3_gazebo_ros2 robot_sim.launch.py \
  world:="$(ros2 pkg prefix --share op3_gazebo_ros2)/worlds/empty.sdf" \
  spawn_ball:=false use_rf_bridge:=false
```

## Node graph and policy contract

```text
op3_keyboard -> cmd_vel (Twist) -> op3_ppo_walking -> ~/validated (Twist)
                                       |
joint_states + imu -> paired frames -> slew limit + heading hold -> ~/policy_command (Twist)
                                       |
                            147 observations -> actor -> 20 position targets
                                       |
           /robotis_op3_position/commands (Float64MultiArray) -> gz_ros2_control

Gazebo /world/empty/pose/info -> independent trajectory evaluation
```

Body-frame forward speed, lateral speed and yaw rate enter indices 6–8 of the newest 49-value frame. The training reward compares the first two components with local horizontal velocity and the third with local gyro z. The adapter passes body-forward x without a sign change. Gazebo displacement verifies its forward sign. Positive heading error produces positive yaw correction. The adapter passes positive y for left and positive yaw for counterclockwise as viewed from above. Each observation conditions the action distribution. It does not specify a foot trajectory or guarantee a particular measured speed.

See the [runtime observation contract](rl-walking-operations.md#runtime-contract) and the [joint mapping](rl-walking-policy.md#compatibility-mapping). World poses support independent evaluation.

## Command evidence

| Request | Upstream environment | Operator behavior and Gazebo evidence |
|---|---|---|
| W, positive x | Uniform x in [−0.6,1.5] m/s | 0.20 default, 0.15–0.20 selectable. Sustained trials at both endpoints. |
| S, negative x | Inside sampler | S requests −0.20 m/s by default. Experimental; stopping can cause a fall. |
| Q/E, ±y | Uniform y in [−0.8,0.8] m/s | Q requests positive y (left); E requests negative y (right). Experimental, capped at ±0.15 m/s. |
| A/D, ±yaw | Uniform yaw in [−0.7,0.7] rad/s | A requests positive yaw (counterclockwise); D requests negative yaw (clockwise). Experimental, capped at ±0.40 rad/s. |
| Space, zero | Ten percent probability of all-zero sample | Normal stop deceleration, one-second joint-space cooldown and measured stand convergence. Zero-action inference standing remains unverified. |
| Speed transitions | New sample after step 500, about 10 s | +/- changes the selected x speed; only a movement key refreshes the key lease. |
| z translation, roll/pitch rates | No actor command slot | Any nonzero value rejects the whole message. |

These are upstream v0.2.0 sampler defaults. The model card identifies this environment and reports forward performance in MuJoCo. Exact sampler overrides and per-axis performance for this checkpoint are unresolved. A directional extension should first test signed body-frame velocity, heading and falls over multiple isolated trials. [Training environment](https://github.com/google-deepmind/mujoco_playground/blob/v0.2.0/mujoco_playground/_src/locomotion/op3/joystick.py) · [Baseline model card](https://huggingface.co/YauhenBichel/op3-humanoid-walking-ppo)

## Controls, states and diagnostics

A dedicated POSIX terminal node implements the requested layout, unsupported-key feedback and press-repeat lease. A terminal delivers bytes without key-up events. A latched keyboard velocity source could renew a stale intent. Release normally produces zero within key_timeout plus one publishing period. The receiver independently checks time since delivery on its next paired sensor frame. Twist has no timestamp or sender identity; keep-last depth one and volatile reliable QoS limit local backlog but cannot authenticate commands or measure network age.

```text
waiting for fresh pair -> stand ramp -> settle -> READY
READY + neutral followed by a fresh single-axis request -> WALKING
WALKING + valid stop -> decelerate -> cooldown -> stand ramp -> settle -> READY
WALKING + invalid / expired request -> cooldown -> stand ramp -> settle -> READY
sensor, tilt, inference or publisher conflict fault -> policy process exits
```

Keyboard parameters are speed (0.20), min_speed (0.15), max_speed (0.20), speed_increment (0.01 m/s), publish_hz (20 wall Hz) and key_timeout (0.7 wall s). forward_speed overrides speed if supplied. lateral_speed defaults to 0.15 m/s and rotation_speed to 0.40 rad/s; both may be lowered. backward_speed accepts 0.15–0.20 m/s and the installed configuration selects 0.20. Bounds may be narrowed. Topic remapping uses cmd_vel_topic:=/path on the launch and --ros-args -r cmd_vel:=/path on the keyboard. Sensor names are relative, the existing controller output is absolute. A multi-robot setup must explicitly remap that output and isolate simulations.

Policy parameters command_timeout (0.35 wall s), acceleration and deceleration (both 0.10 m/s²) apply in external mode. The adapter accepts one requested axis at a time. Forward clips at 0.20 m/s, reverse at −0.20 m/s, and nonzero x magnitudes below 0.15 request cooldown. Nonfinite values, unused axes and combined requests also request cooldown. Linear rate limits have units m/s²; the yaw limiter uses the same numerical settings in rad/s². After gait activation, the actor command ramps from zero over `startup_ramp_seconds` (default 0.30 simulated s). The same startup ramp applies to fixed-command launches. Live external request changes use the configured per-component rate × 0.02 s. With heading hold enabled, `heading_yaw_acceleration` limits yaw handoffs to 0.8 rad/s² by default, or 0.016 rad/s per actor frame. A 0.40 rad/s turn can take 0.50 s to reach its full request under this cap. Configure these rates with the matching `policy_sim.launch.py` arguments. A zero startup duration selects immediate application of the base request for comparison. A valid zero request ramps the last command sent to the policy down to zero in `stop_ramp_seconds` (default 0.50 simulated s), then enters the one-second joint cooldown. Fixed-command runs start this ramp at their scheduled duration. The yaw ramp respects `heading_yaw_acceleration` when heading hold is enabled, which can extend the configured stop time. The sender keeps publishing zeros during braking to renew its lease. A new movement request waits for the next neutral handshake. Invalid requests and lease expiry immediately enter cooldown. Set `stop_ramp_seconds:=0.0` to reproduce an immediate cutoff on normal stops. Autonomous duration does not terminate manual mode.

Missing initial sensors inhibit all targets. During operation the simulation-time watchdog checks age (0.12 s), pairing (5 ms), quaternion validity, joint limits and tilt (0.55 rad). Actor and target failures stop output. Simulated time pauses also pause the sensor watchdog. A process fault requires operator restart; the existing controller can retain its last setpoint. There is no torque-disable or certified emergency stop. Nominal adjacent actor targets differ by at most 0.6 rad, equivalent to 30 rad/s at 50 Hz, below the expanded simulation URDF's 100 rad/s limit. Actual joint velocities are not independently supervised.

Inspect requests, accepted commands and the command sampled for each inference with ros2 topic echo on /cmd_vel, /op3_ppo_walking/validated and /op3_ppo_walking/policy_command. The last stream is silent outside inference. READY requires a settled pose, tilt ≤0.08 rad and gyro norm ≤0.10 rad/s for 0.5 simulated seconds. If waiting, check /clock, both sensor stamps, controller activation, domain and partition. If READY but stationary, release all movement keys to send neutral before trying again. Check publisher counts with ros2 topic info -v. Use the [operations guide](rl-walking-operations.md) for model provisioning, launch troubleshooting and pose capture.

## Lateral and yaw implementation review

| Defect in the reviewed implementation | Correction |
|---|---|
| A/D published lateral speed, Q/E published yaw, and the prompt described Q/E as unavailable. | Q/E now set only linear.y. A/D set only angular.z. The terminal prints requested vx, vy and yaw with their units. |
| Parameter validation was commented out and +/- referenced an uninitialized variable. | Validate keyboard settings on startup; +/- adjusts the forward speed actually published. |
| The receiver checked vx and vy for finiteness but omitted angular.z and forwarded unbounded values. | Check all commanded axes before clipping. Invalid messages disarm and request cooldown. A valid all-zero Twist arms the receiver. |
| A pure yaw request qualified as neutral because only x and y were checked. A READY robot required nonzero x to start. | Both tests consider the full (vx, vy, yaw) vector. Either signed lateral or yaw request can start from READY after neutral. |
| Forward heading hold could replace an operator yaw command with the correction toward a previous heading. | Suspend heading hold for external non-forward requests and while a filtered lateral/yaw component is nonzero. On returning to pure forward walking, capture the current IMU heading. |
| The per-component limiter applied the positive increment as acceleration and the negative increment as deceleration even when moving in the negative direction. | Select the rate by growth or decrease in magnitude; decelerate through zero on sign reversal. |

Use Space between directional trials. During direct key changes, separate component slew limits can briefly produce a blended actor input even though the receiver accepts only single-axis requests. Starting from READY retains the existing immediate command at the first gait frame. Turning and lateral movement still rely entirely on the checkpoint actor. The original axis trials used ±0.15; later yaw trials evaluated ±0.40 rad/s.

### Reproducing the signed-axis trials

From the DevPod build and launch as above with external_commands enabled and default track_line. Use a fresh world for each key. In terminals with the same Gazebo partition and ROS domain, start the following observers before holding the key:

```bash
gz topic -e -t /world/empty/pose/info > /tmp/axis.pose
ros2 topic echo /op3_ppo_walking/policy_command geometry_msgs/msg/Twist
```

Capture the launch output in /tmp/axis.log. After READY and a neutral message, repeat one key at 10 Hz for 4.5 wall seconds and press Space. Inspect the actor topic for the expected nonzero component, the terminal for the requested component, and the launch log for cooldown or fault. End capture, then measure the first four simulated seconds of walking:

```bash
python3 /home/ws/src/rl_walking_policy/tools/summarize_axis_trial.py /tmp/axis.log /tmp/axis.pose
```

The evaluator rotates each world-plane displacement into the robot's yaw-aligned body frame at the segment midpoint, sums signed forward and leftward travel, and divides by elapsed simulation time. It sums wrapped heading increments for mean yaw rate. This compensates for heading drift when assessing lateral movement. A startup fault has no walking interval and must be recorded separately.

## Historical forward validation in the GPU DevPod

ROS Jazzy, Gazebo 8.16.0. Run colcon test --packages-select rl_walking_policy followed by colcon test-result --verbose. Twenty tests passed, including invalid Twist, neutral handshake, clipping and publisher conflict. Separate ROS graph injections with synthetic time and sensors terminated the node on stale IMU at 0.120 s, inverted IMU at 3.142 rad, and two Twist publishers. A missing sensor before startup prevents activation. Fresh simulations used keyboard bytes through a pseudo-terminal, with an independent Gazebo recorder.

| Autonomous 12 s at 0.20 | Forward displacement | End cross-track | Heading change | Mean world vx | Peak active tilt | End |
|---|---:|---:|---:|---:|---:|---|
| Before | 0.759 m | −0.090 m | +0.0068 rad | 0.0633 m/s | 0.096 rad | cooldown complete |
| After | 0.651 m | −0.071 m | −0.0219 rad | 0.0544 m/s | 0.071 rad | fell during cooldown at 0.557 rad |

Both completed 601 steps in 12.00 simulated seconds. One trial per version cannot establish a regression in stability. Earlier runs also include falls in cooldown.

Three approximately four-second keyboard walks at 0.20 completed cooldown after Space, key-repeat expiry and keyboard process kill, respectively. Three further walks swept down and up in steps of 0.01, completing the same stop sequence. A sustained 0.15 request advanced 0.427 m with −0.051 m lateral displacement and +0.065 rad heading change over about 12 simulated seconds. The low-speed run measured 19.97 wall Hz on cmd_vel, 49.99 simulated Hz on policy_command and 50.00 simulated Hz on the controller topic. The observed real-time factor during sampling was 1.000. Cooldown completion was approximately one second after stop detection. That measures target interpolation, not time to zero base speed. The [ten-cycle ledger](rl-walking-evidence/keyboard-trials.csv) reports ground-truth roll, pitch, yaw rate and displacement over fixed 3.8 or 11.8 simulated-second windows starting at each activation. It includes a second three-cycle speed sweep after the final keyboard input changes. End-to-end processing latency remains unmeasured.

To reproduce, start pose capture before launch with gz topic -e -t /world/empty/pose/info. For timed autonomous runs use tools/summarize_trial.py on the launch log and capture. In manual mode repeat W at 10 Hz, stop separately using Space, no further input and termination of only the keyboard. Check the cooldown and READY events before each restart. Compare against matched active intervals; keep simulator timestamps and wall time separate.

### Display-free operation

The GPU DevPod display-backed launch loaded the model and completed the keyboard trials. A separate server-only attempt with DISPLAY unset and Gazebo options -s --headless-rendering exited 139. Ogre reported EGL initialization failure on /dev/dri/card2 and failed to create a render window. The installed EGL vendor directory listed Mesa. The no-GPU container and a usable display-free EGL configuration remain unverified.

## Physical deployment roadmap

Reuse Twist input, actor, observation builder and checkpoint-to-joint mapping after confirming the physical frames and calibration. Replace the simulation position publisher with an exclusively owned OP3 Manager/ROBOTIS Framework adapter. Measure OpenCR IMU axes, quaternion availability, encoder signs, offsets, joint order, latency and jitter. Verify DYNAMIXEL position, velocity, current and thermal limits and implement independent watchdogs, ownership arbitration and an operator emergency stop. Validate a balance-aware stopping transition and actuator fault behavior before considering supported physical trials. The simulation cooldown and ROS graph count check do not establish hardware safety.

In the final receiver regression, all three speed-sweep cycles completed cooldown again. A separate subscriber timestamped receipt of each changed positive Twist and its matching validated echo with a monotonic clock. Across 22 matched changes the median interval was 0.361 ms (range 0.257–0.516 ms). This includes observer scheduling and excludes time to the next inference frame, joint response and base motion.

## Initial signed-axis results at ±0.15

ROS 2 Jazzy and Gazebo Sim 8.16.0 in the display-backed DevPod. Eight walks completed cooldown across nine fresh launches. Each signed direction was verified twice against ground truth. One D launch tripped the stale-IMU guard before READY at age 0.131 s. The means below cover the first four simulated seconds:

| Key | Request | Trial 1 measured | Trial 2 measured |
|---|---:|---:|---:|
| Q, left | +0.15 m/s | +0.0376 m/s | +0.0495 m/s |
| E, right | −0.15 m/s | −0.0391 m/s | −0.0655 m/s |
| A, CCW | +0.15 rad/s | +0.0262 rad/s | +0.0508 rad/s |
| D, CW | −0.15 rad/s | −0.0550 rad/s | −0.0383 rad/s |

Measured rates were below the requests. One leftward trial produced −0.0962 rad/s of incidental yaw. These results support short signed-direction experiments. Longer runs, accurate tracking and robust stopping remain unqualified. In the final controller trials the observer captured 213–225 actor messages per run. Every captured message matched the requested signed component, with the other five Twist fields zero. In the first Q/E trials ROS CLI type discovery failed before publication; those measurements use the keyboard report and ground truth. Explicitly supplying the message type fixed capture on repeat. See the [nine-launch ledger](rl-walking-evidence/signed-axis-trials.csv).

The final package build and all 27 tests passed. Regression tests cover neutral arming, pure lateral and yaw requests, clipping, nonfinite yaw, expiry, signed actor inputs and heading recapture after turning.

## Earlier reverse trials at the −0.15 keyboard limit

S publishes a negative body-frame linear.x using the positive backward_speed magnitude. Its supported value is 0.15 m/s. The reviewed keyboard default of 0.20 failed its own startup validation when launched without a YAML file. Both the corrected code default and the installed YAML use 0.15. After neutral arming, the receiver passes −0.15, clips more-negative external requests to −0.15, and requests cooldown for a nonzero magnitude below 0.15. The actor receives x in frame slot 6. Forward heading guidance stays off during reverse and during the negative and zero portions of an S-to-W transition. It captures the current IMU heading on the first pure-forward frame with positive filtered x.

Repeat the signed-axis trial procedure with S. In three fresh display-backed runs, 672 captured actor messages all had x = −0.15 m/s within float precision and the other five Twist components zero. Two runs used the executable defaults, one the installed YAML. Gazebo measured mean body x velocities of −0.00104, −0.00128 and −0.00093 m/s. At these rates the robot moved backward only 3.7–5.1 mm over roughly four simulated seconds. All three completed Space-triggered cooldown. This verifies command delivery and the sign of a small displacement; it does not establish a usable backward gait. [Keyboard trial ledger](rl-walking-evidence/reverse-keyboard-trials.csv)

The reverse regression tests exercise default keyboard startup, the exact S message, neutral arming, clipping, rejection of small commands, signed actor input and the timing of forward heading recapture. Thirty package tests passed.

To isolate the gait response from keyboard processing, two additional active runs used the existing autonomous command entry point, each in a fresh empty world:

```bash
ros2 launch rl_walking_policy policy_sim.launch.py command_vx:=-0.15 duration:=12.0
ros2 launch rl_walking_policy policy_sim.launch.py command_vx:=-0.20 duration:=12.0
```

| Autonomous request | Observed body-x distance over ~12 sim s | Mean body vx | Outcome |
|---|---:|---:|---|
| −0.15 m/s | −0.0085 m | −0.00071 m/s | 601 steps; cooldown completed |
| −0.20 m/s | −0.6253 m | −0.05216 m/s | 602 steps; fall guard during cooldown at 0.566 rad |

Two earlier launch attempts produced no walking measurement: the −0.15 run faulted on sensor synchronization before inference, and the −0.20 run timed out waiting for simulation clock delivery. The larger command produced substantial backward travel in one active trial. Its stopping behavior requires further evaluation before enabling that magnitude for keyboard control.

## Current S-key operating point

The installed keyboard YAML now selects 0.20 m/s backward magnitude, and the receiver allows linear.x down to −0.20 m/s. The earlier −0.15 limit produced only millimetres of movement. Three fresh keyboard-driven empty-world trials at −0.20 produced visible backward displacement and completed Space-triggered cooldown. See the [body-frame measurements](rl-walking-evidence/reverse-effective-trials.csv). The earlier longer trial fell during cooldown; repeated short stops do not qualify long-duration stopping. Rebuild the package and restart both policy and keyboard terminals to load the new receiver and YAML.
