# RL-FIDELITY-009 | OP3 actuator response

**Actuator mismatch supported.** With identical position targets and no foot contact, Gazebo reproduced 51.5% of the held input amplitude at 2 Hz. MuJoCo reproduced 105.6–111.4%. Gazebo also lagged more at 0.5–2 Hz, but less at 3–4 Hz. The mismatch survived gravity loading. The unchanged velocity-based position path explains most of the reduced excursion on the [earlier ball-free Gazebo walk](../../docs/architecture/rl-walking-evidence/gait-fidelity.md). These tests do not establish a cause for foot slip, falls or every visual difference.

[All 80 metric rows](results/metrics.csv) · [Native data](raw/) · [Evidence and revisions](evidence/) · [Reproduction and data dictionary](PROTOCOL.md)

## Identical inputs, different responses

The table covers right-side joints in zero gravity. Rise is 10–90% of measured step change. Settling requires staying within 0.003 rad of the command for the rest of the 1.5 s hold. Error is target minus mean final position. Replay covers all 277 original commands, including startup and braking.

| Joint | Engine | Rise ms | Settle ms | Overshoot | Error mrad | Replay range / target | Replay RMSE rad |
|---|---|---:|---:|---:|---:|---:|---:|
| Hip pitch | MuJoCo | 85.9 | 276 | 12.85% | +0.01 | 0.856 | 0.0779 |
| | Gazebo | 290.7 | 397 | <0.01% | <0.01 | 0.463 | 0.0737 |
| Knee | MuJoCo | 84.7 | 256 | 9.49% | −0.48 | 0.763 | 0.0673 |
| | Gazebo | 290.7 | 397 | <0.01% | <0.01 | 0.308 | 0.0636 |
| Ankle pitch | MuJoCo | 82.2 | 240 | 8.67% | −0.54 | 0.838 | 0.0375 |
| | Gazebo | 290.7 | 397 | <0.01% | <0.01 | 0.440 | 0.0374 |
| Shoulder pitch | MuJoCo | 84.7 | 248 | 8.35% | −0.55 | 0.942 | 0.0451 |
| | Gazebo | 290.7 | 397 | <0.01% | <0.01 | 0.488 | 0.0457 |

The knee moved through **0.114 rad in Gazebo versus 0.284 rad in MuJoCo** on the same replay. Gazebo had slightly smaller knee tracking RMSE despite losing much more excursion. Phase and overshoot affect pointwise error, so RMSE alone gives a misleading ranking here.

![Right joint steps and identical forward target replay](results/supported.png)

## Frequency response and model check

Values span the four joints. Positive angles denote lag relative to the fundamental of the 50 Hz held position input.

| Hz | MuJoCo amplitude ratio | Gazebo amplitude ratio | MuJoCo lag | Gazebo lag |
|---:|---:|---:|---:|---:|
| 0.5 | 1.001–1.007 | 0.923 | 10.4–10.7° | 22.6° |
| 1 | 1.017–1.034 | 0.769 | 20.0–20.3° | 39.7° |
| 2 | 1.056–1.114 | 0.515 | 42.7–46.6° | 59.0° |
| 3 | 0.972–1.007 | 0.372 | 72.3–82.0° | 68.2° |
| 4 | 0.689–0.747 | 0.288 | 99.8–111.3° | 73.3° |

![Amplitude and phase versus frequency](results/frequency.png)

For ideal velocity following, dq/dt = 0.015 × 500 × (target − q). The resulting time constant is **133.33 ms**. Fitting log step error from 10% to 90% gave **132.33 ms**, consistent with updating the feedback every 2 ms (error multiplier 0.985). Across the sweep the continuous prediction missed Gazebo by at most 0.00287 in amplitude ratio and 0.212° in phase. Its replay residual was ≤0.00026 rad RMS on the four axes.

As a separate check, I propagated that same model through the archived walking targets with no delay fitting. Over seconds [2,5), the right knee range was 0.1125 rad predicted and 0.1114 rad measured. [All four residuals](results/historical.csv) were 0.00068–0.00149 rad RMS, 3.2–3.7% of measured motion SD. Historical samples precede publication and lack application timestamps. This is strong evidence for the attenuation mechanism within that trial, not a measurement of ROS latency.

## Gravity and effort

[Gravity-loaded plots](results/gravity.png) · [Load check](results/loads.csv)

The fixed torso and −9.8 m/s² gravity loaded each hanging limb through its own mass. Nominal gravity torques agreed within 10⁻⁸ N·m on the four axes. At 2 Hz Gazebo remained at 0.515 and 59.0°. MuJoCo measured 1.052–1.095 and 42.6–45.3°. The loaded knee retained 0.308 versus 0.753 of replay range, respectively. MuJoCo's loaded hip, knee and shoulder settled outside the commanded ±3 mrad band. The knee's signed error was −8.35 mrad. Ground reaction loads and impacts were excluded.

No step or sine reached the MuJoCo ±5 N·m cap. During replay the right hip hit it for 5 of 1,385 physics samples (0.36%) in each condition, the left hip for 3 unloaded and 2 loaded. Gazebo exposes velocity commands and a transmitted wrench. A motor-torque saturation rate cannot be inferred from that wrench.

## Minimal proposal for a separate task

Keep the existing position target interface and frozen baseline. Add an opt-in **simulation-only** actuator backend consuming the same held targets. Match force-limited position torque, passive damping, friction loss and reflected inertia separately, accounting for existing passive joint terms. Preserve controller safety checks and leave hardware parameters independent. A scalar velocity gain cannot reproduce both the observed resonance and the high-frequency phase crossover.

Gate any candidate on held-out step and frequency response, replay range and lag, torque limits, gravity sag and repeatability. Then compare matched ball-free walking, loaded stance slip, tilt, falls and recovery against the original baseline. No replacement, gain tuning or production changes were made here.
