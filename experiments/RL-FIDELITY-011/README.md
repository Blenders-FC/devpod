# RL-FIDELITY-011 — Free-base contact safety stop

**Revise the experimental backend before walking. Keep the velocity backend as default.** A 2 mm bilateral touchdown under constant nominal targets caused a rapid collapse. The first contact impulse accelerated the joints as if the reflected inertia were absent. The fixture stopped at 315 ms. Closed-loop fidelity remains unknown.

## Attempt ledger

| Configuration | Free-base hold | Base height at 312 ms | Tilt at 312 ms | Right knee at 312 ms | Forward trials attempted |
|---|---|---:|---:|---:|---:|
| A MuJoCo | 1 completed, 3 s | 241.6 mm | 0.064 rad | −1.177 rad | 0/5 |
| B Gazebo velocity | Unrun | — | — | — | 0/5 |
| C Gazebo reference | 1 aborted by tilt guard | 88.1 mm | 0.536 rad | −2.827 rad | 0/5 |

A ran first. Both simulations started fresh at 246.784 mm, upright, zero velocity, with the same 20 bent-knee joint positions and targets from [009](../RL-FIDELITY-009/README.md). Gravity was −9.8 m/s². No base constraint, ball, guidance or PPO. A uses the pinned feet model with mesh visuals removed, a plane, native 4 ms steps and constant controls. C uses the empty world, the saved URDF with nominal initial values, the existing reference conversion and DART at 1 ms. Its single box per foot differs from A’s two overlapping boxes. Contact, integration, friction loss and solver laws differ. A has foot contacts only. C retains body collisions.

The synchronous [010](../RL-FIDELITY-010/README.md) fixture activates the installed plugin directly, claims position ports and writes every physics step, with 2 ms reads and 20 ms target holds. It bypasses the controller manager and native walking startup. This isolates the actuator under load. It cannot establish ROS activation, policy behavior or walking safety. No backend fault or nonfinite sample was observed. The stop came from the experiment's 0.55 rad tilt threshold ([response.cpp lines 187–215](response.cpp#L187), [log line 63](drop01/run.log#L63)). Process exit alone is insufficient to score this test.

![Time-aligned touchdown, knee collapse, force and energy traces](drop01/contact.png)

## Failure chronology

- Both feet contacted the ground on the Gazebo interval ending at 21 ms, with a combined vertical impulse of 0.1428 N·s. A first reported contact at 20 ms before its next integration. C’s right knee went from rest to −3.456 rad/s in one step. A’s largest right-knee change over any 4 ms was 0.034 rad/s.
- The next numerical bias at that knee was −155.54 N·m. Its motor first saturated at 63 ms and spent 80.3% of the truncated run saturated. Across all joint samples 25.9% saturated. The explicit motor stayed within ±5 N·m. Peak absolute bias was 820.53 N·m and composite input reached 800.14 N·m. These inputs include compensation for implicit damping. Neither measures transmitted torque.
- Both feet lost positive normal load for one sample at 72 ms. There was no prolonged bouncing sequence. Hip-pitch links struck the floor at 212 ms. At 215 ms the right knee reached its lower limit, with a 10.15 rad/s one-step speed change. Peak total vertical reaction reached 2.06 kN. Later contacts include the elbow links. Base horizontal displacement peaked at 12.6 mm. At cutoff, height was 87.9 mm, tilt 0.5514 rad and world pitch-axis rate −5.11 rad/s. The run ended too early to assess sustained oscillation or recovery.
- A finished at 241.8 mm with 0.058 rad tilt. Its peak motor magnitude was 0.975 N·m. One pair establishes a failure case, with no repeatability or population estimate.

## Why the armature approximation fails this check

[Offline analysis](analyze.py) maps the recorded Gazebo state into the matched MuJoCo link model. At first impact it projects every ground reaction onto generalized coordinates using the pre-step contact point Jacobians and integrates for 1 ms. The independent required impulse is mass matrix times velocity change plus integrated bias forces minus motor and passive impulses. Joint velocities and target errors start effectively at zero. Subtracting 0.045 times each joint velocity change removes the intended rotor contribution. The result depends on measured reactions, avoiding any assumption of identical ground forces across engines.

| First impact, right knee | Angular impulse (N·m·s) |
|---|---:|
| From ground wrenches | −0.003699 |
| Required by links alone | −0.003699 |
| Required including armature | −0.159240 |

Across the six base and twenty joint coordinates, absolute component errors without rotors were below 7e−10 in corresponding linear or angular impulse units. Including rotors leaves up to 0.15554 N·m·s error. The [servo](../../src/op3_reference_actuator/include/op3_reference_actuator/servo.hpp) feeds the post-impact speed into the following step's compensation. The supported-motion cancellation does not impose the same inertia on the constraint impulse. This explains the first jump and is a strong candidate for the subsequent collapse. Later joint limits and body impacts confound attribution of the entire fall.

At first impact, inferred link mechanical energy decreased by 0.0134 J. Assigning rotor kinetic energy to the measured velocities adds 0.8241 J, giving a net increase of 0.8107 J with effectively zero motor work. The inferred system peaked 20.36 J above its initial energy at 216 ms despite −28.70 J cumulative motor work. These are matched-model estimates including potential energy. The rotor energy is hypothetical. This is evidence against the intended dynamics, not a measurement of energy stored by DART or a complete contact-work balance.

## Scope and next experiments

The unsafe collapse triggered the required stop. Zero-command PPO, native startup, pause/resume/reset, all 15 forward trials, stopping and recovery, gait metrics and synchronized camera sequences were withheld. No gait ranking, loaded walking slip, fall rate or controller fault rate can be inferred. No controller, policy, gain, hardware, contact or default changes.

1. In a separate simulation task, compare a single constrained hinge impact against its analytic effective mass with and without reflected inertia. Log the velocity before and after constraint resolution separately if available.
2. Isolate the next-step effect with a prescribed impulse followed by free motion. Compare against an equivalent physical inertia in a separate fixture. Measure momentum, work and bias before introducing additional contacts.
3. Require a new candidate to pass the bilateral hold without collapse and account for impact momentum and energy before resuming the remaining phase 1 tests. Only then run the paired walking protocol.

## Reproduction and raw channels

[Metadata and hashes](drop01/metadata.txt) and [numeric results](drop01/summary.txt) accompany all attempts. From the Jazzy workspace with the 010 overlay and MuJoCo 3.13.0 available, reanalyze without simulation using the first four commands. The remaining commands reproduce the **failed simulation only** in a fresh directory. Inspect the guard log and row count.

```sh
. ./install/setup.sh
Y=experiments/RL-FIDELITY-011
export PYTHONPATH="/tmp/op3-fidelity-009/python:$PWD/experiments/RL-FIDELITY-010:$PWD/src/rl_walking_policy/tools:$PYTHONPATH"
python3 "$Y/analyze.py" "$Y/drop01"
cmake -S "$Y" -B /tmp/fidelity011/build
cmake --build /tmp/fidelity011/build
export GZ_SIM_SYSTEM_PLUGIN_PATH="/tmp/fidelity011/build:$GZ_SIM_SYSTEM_PLUGIN_PATH"
export GZ_PARTITION=op3_free_$$ ROS_DOMAIN_ID=176 ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
python3 "$Y/drop.py" "$Y/reproduction"
```

- Gazebo binary rows use native float64 and end-of-step seconds. Commands apply at the start of that interval. Joint order follows input.txt. gazebo.bin has 183 columns with time, 20 sets of target, motor, damping, friction, bias and composite, 20 sets of position, speed and axis-projected transmitted torque, then base position and rotation norms.
- motion.bin has 240 columns with time, 20 force/velocity command pairs, base and left/right ankle world poses and twists (xyz, xyzw, linear and angular), then 20 joint position, speed and local transmitted force/torque xyz sets. contacts.txt records time, collision names, world point and force on ground. Impulses are force times timestep. No separate solver substep impulse or internal rotor state is exposed.
- mj.npz state rows are pre-step time, native qpos and qvel, 20 each of motor, passive and combined constraint forces in input order, then native geom positions and rotation matrices. Contacts contain time, geom IDs, point and six contact-frame wrench components. MuJoCo transmitted joint wrenches were not acquired. reference.xml and the Gazebo fixture files preserve the models.
