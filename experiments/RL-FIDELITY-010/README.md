# RL-FIDELITY-010 | OP3 reference actuator

**The experimental backend passed the provisional actuator tests on all four right-side joints.** With identical recorded targets the knee moved through 0.2849 rad, compared with 0.2835 rad in MuJoCo and 0.1143 rad in the original Gazebo backend. The velocity backend remains the default. These are supported-model results. There was no closed-loop walk, ground contact or hardware test.

[Backend design](../../src/op3_reference_actuator/README.md) · [Reproduction and data dictionary](PROTOCOL.md) · [Measurements](raw/) · [Full metrics](results/metrics.csv) · [Numerical criteria](results/acceptance.csv)

## Selection

In a sourced Jazzy DevPod after the [build](PROTOCOL.md), use the existing launch argument `actuator_backend:=velocity` (default) or `actuator_backend:=reference`. Both `op3_gazebo_ros2 robot_sim.launch.py` and `rl_walking_policy policy_sim.launch.py` accept it. Selection takes effect when spawning a model. It cannot change an already running simulation. The reference path requires DART and a 1 ms world. Do not load it on a physical robot.

The following selects the simulation model without starting PPO. This ordinary launch has a free base. Use the fixed-base fixture in the protocol for characterization.

```bash
world="$(ros2 pkg prefix --share op3_gazebo_ros2)/worlds/empty.sdf"
OP3_SIM_POSITION_GAIN=0.015 ros2 launch op3_gazebo_ros2 robot_sim.launch.py \
  world:="$world" spawn_ball:=false use_rf_bridge:=false actuator_backend:=reference
```

Replace `reference` with `velocity` for the frozen baseline. The environment setting pins the previous comparison gain for that path. The reference plugin ignores it. Launch defaults, safety checks, target order, joint and IMU topics, policy weights, observations and contact properties are unchanged.

## Comparison

The same 20 position targets were held at 50 Hz. A and B use [frozen RL-FIDELITY-009 data](../RL-FIDELITY-009/README.md) for steps, sine sweeps and replay. C is the new plugin. Units are radians for peak-to-peak replay excursion and milliseconds for 10–90% rise.

| Joint | A MuJoCo range | B velocity range | C reference range | A rise | B rise | C rise |
|---|---:|---:|---:|---:|---:|---:|
| Hip pitch | 0.3076 | 0.1664 | 0.3098 | 85.9 | 290.7 | 86.7 |
| Knee | 0.2835 | 0.1143 | 0.2849 | 84.7 | 290.7 | 84.9 |
| Ankle pitch | 0.1556 | 0.0817 | 0.1565 | 82.2 | 290.7 | 83.8 |
| Shoulder pitch | 0.2158 | 0.1120 | 0.2177 | 84.7 | 290.7 | 84.1 |

![Zero-gravity steps and replay](results/supported.png)

At 2 Hz, C reproduced 1.057–1.119 of input amplitude with 45.1–48.5° lag. A produced 1.056–1.114 and 42.7–46.6°. B produced 0.515 and 59.0°. At 3 Hz C measured 0.972–0.994 and 75.7–85.3°. At 4 Hz C measured 0.670–0.727 and 103.6–114.8°. Every axis remained bounded through the sweep and subsequent holds. Differences at higher frequencies are visible in the phase plot.

![Three-way frequency response](results/frequency.png)

## Acceptance matrix

All cells pass. Values are worst absolute differences from A for C across zero gravity and gravity where both were tested. Gain and phase columns use the unloaded 0.5, 1 and 2 Hz sweep. The loaded 2 Hz check separately stayed within 0.0071 and 2.43°. Overshoot differences use percentage points. For the qualitative gravity criterion I used the previous 0.003 rad settling band as a tolerance on the **difference** in final error. No supplied threshold was relaxed.

| Joint | Motor ≤5 N·m | Rise ≤15% | Overshoot ≤5 pp | Gain ≤0.10 | Lag ≤10° | Replay ≤15% | Gravity ≤3 mrad | 3–4 Hz and stability |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Hip pitch | 5.0 | 2.80% | 0.59 | 0.0051 | 1.88° | 0.72% | 0.007 | Pass |
| Knee | 5.0 | 0.26% | 1.29 | 0.0037 | 2.19° | 0.49% | 0.446 | Pass |
| Ankle pitch | 5.0 | 1.88% | 1.36 | 0.0021 | 2.40° | 0.63% | 0.555 | Pass |
| Shoulder pitch | 5.0 | 0.77% | 1.56 | 0.0071 | 1.50° | 0.86% | 0.521 | Pass |

[Gravity-loaded steps and replay](results/gravity.png) · [Independent trajectories and saturation](results/extra.png) · [Held-out and timestep metrics](results/validation.csv)

* **Gravity.** The loaded knee's final error was −7.91 mrad versus −8.35 mrad in MuJoCo. Both retain gravity sag beyond the command settling band. The relevant test here is fidelity to that response.
* **Independent inputs.** On previously unused mixed-frequency targets C differed from A by 0.00102–0.00120 rad RMS, compared with 0.0189–0.0208 for B. The ±0.26 rad challenge saturated C for 4.4–5.05% of its two-second window. The cap held on every recorded joint. Halving the step to 0.5 ms changed C by at most 0.000491 rad on mixed inputs and 0.00115 rad during the limit challenge.
* **Force balance.** The installed DART API lacks a direct armature field. Implicit damping and a matched same-step bias implement the 0.045 kg·m² inertia term for unconstrained motion. The explicit motor is independently limited. The composite solver input reached 262.6 N·m at 0.5 ms, mostly the cancelling numerical term. It is unsuitable as a motor torque signal. [Measured transmitted torque](results/balance.csv) agreed with motor plus passive terms minus rotor momentum change per second within 4.2×10⁻¹⁴ N·m over 241,080 native steps.
* **Baseline and lifecycle.** The installed default launch generated the original robot XML. Both controller stacks accepted position commands, published both joint-state streams and IMU, paused/resumed and switched controllers. A Gazebo time reset recreated the reference manager with no controllers. Reloading both restored tracking. A rewind within a retained plugin instance instead latches a fault for safe respawn. [ROS tests](results/tests.txt) · [Velocity log](raw/velocity.log) · [Reference log](raw/reference.log)

**Remaining limits.** The friction approximation loses true static stiction. Constraint impulses can bypass the implicit inertia approximation. The mounted fixture excludes impacts, base motion and ground loads. Reinitialization on retained entities and fresh starts were exercised, but arbitrary mid-motion deletion and reinsertion were not characterized. No walking, slip, policy stability or physical deployment conclusion follows.
