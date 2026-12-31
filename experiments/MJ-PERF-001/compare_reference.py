"""Compare native rollout against the existing host reference, on CPU."""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import sys
from time import perf_counter

import jax
import numpy as np

from benchmark import Walker, motion, profile, rss_mib, timing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--command", nargs=3, type=float, default=[0.4, 0, 0])
    args = parser.parse_args()
    if jax.default_backend() != "cpu":
        parser.error("Set JAX_PLATFORMS=cpu before running this comparison")
    sys.path.insert(0, str(args.reference.resolve()))
    from environment import FixedCommandJoystick
    from policy import OP3Policy
    from mujoco_playground._src import mjx_env
    from mujoco_playground._src.locomotion.op3 import op3_constants

    if not mjx_env.MENAGERIE_PATH.is_dir():
        parser.error("The reference Menagerie directory must already exist")
    checkpoint = args.reference / "policies/baseline/policy.npz"
    started = perf_counter()
    env = FixedCommandJoystick(*args.command, obs_noise=0)
    actor = OP3Policy(checkpoint)
    initialization = perf_counter() - started

    predict = jax.jit(actor.predict)

    @jax.jit
    def cycle(state):
        action = actor.predict(state.obs)
        return env.step(state, action), action

    @jax.jit
    def get_velocity(data):
        local = env.get_local_linvel(data)
        return jax.numpy.stack((local[0], local[1], env.get_gyro(data)[2]))

    started = perf_counter()
    state = jax.block_until_ready(jax.jit(env.reset)(jax.random.PRNGKey(42)))
    reset_jit = perf_counter() - started
    started = perf_counter()
    warm_state, warm_action = jax.block_until_ready(cycle(state))
    first_cycle_jit = perf_counter() - started
    # The reset state and its post-cycle successor can have different JAX
    # signatures. Warm both before measuring the rollout from the reset state.
    started = perf_counter()
    jax.block_until_ready(cycle(warm_state))
    next_cycle_jit = perf_counter() - started

    started = perf_counter()
    jax.block_until_ready(get_velocity(state.data))
    velocity_jit = perf_counter() - started

    walker = Walker(op3_constants.FEET_ONLY_XML.parent, mjx_env.MENAGERIE_PATH,
                    checkpoint, args.command)
    model_attributes = (
        "body_mass", "body_inertia", "geom_friction", "geom_solref", "geom_solimp",
        "geom_size", "geom_contype", "geom_conaffinity", "mesh_vert", "dof_armature",
        "dof_frictionloss", "dof_damping", "actuator_gainprm", "actuator_biasprm",
        "actuator_ctrlrange", "actuator_forcerange",
    )
    for name in model_attributes:
        np.testing.assert_array_equal(getattr(walker.model, name), getattr(env.mj_model, name))
    for name in ("timestep", "integrator", "solver", "iterations", "ls_iterations",
                 "ccd_iterations", "cone", "gravity", "disableflags", "enableflags"):
        np.testing.assert_array_equal(getattr(walker.model.opt, name), getattr(env.mj_model.opt, name))
    for name in ("qpos", "qvel", "ctrl"):
        np.testing.assert_array_equal(getattr(walker.data, name), getattr(state.data, name))
    np.testing.assert_allclose(walker.obs, state.obs, atol=1e-6, rtol=0)
    np.testing.assert_allclose(walker.policy.act(walker.obs), warm_action, atol=1e-5, rtol=0)
    walker.walk()
    first_ctrl_error = float(np.max(np.abs(walker.data.ctrl - np.asarray(warm_state.data.ctrl))))
    first_qpos_error = float(np.max(np.abs(walker.data.qpos - np.asarray(warm_state.data.qpos))))
    walker.reset()
    with ExitStack() as stack:
        native = profile(walker, "policy", 500, 1, stack)

    # Retain only the arrays needed for comparison. Time complete synchronized
    # steps, with tracking and host copy overhead included in total wall time.
    cycle_times, qpos, velocity, observations, actions = [], [], [], [], []
    done = False
    start = perf_counter()
    for _ in range(500):
        observations.append(np.asarray(state.obs))
        tick = perf_counter()
        state, action = jax.block_until_ready(cycle(state))
        cycle_times.append(perf_counter() - tick)
        actions.append(np.asarray(action))
        qpos.append(np.asarray(state.data.qpos))
        velocity.append(np.asarray(get_velocity(state.data)))
        done = bool(state.done)
        if done:
            break
    elapsed = perf_counter() - start
    peak_rss = rss_mib()
    started = perf_counter()
    jax.block_until_ready(predict(observations[0]))
    actor_jit = perf_counter() - started
    inputs = jax.device_put(np.asarray(observations))
    inputs = [jax.block_until_ready(x) for x in inputs]
    actor_times = []
    for obs in inputs:
        tick = perf_counter()
        jax.block_until_ready(predict(obs))
        actor_times.append(perf_counter() - tick)
    actor_error = float(np.max(np.abs(np.stack([walker.policy.act(o) for o in observations]) - actions)))
    if actor_error > 1e-5:
        raise ValueError(f"NumPy/JAX action mismatch {actor_error}")
    count = len(cycle_times)
    native.pop("peak_rss_mib")  # This process already loaded JAX.
    print(json.dumps({
        "jax": jax.__version__, "mjx_impl": env.mjx_model.impl.value,
        "cycles": count, "steady_wall_s": elapsed,
        "rtf": count * env.dt / elapsed,
        "physics_steps_per_s": count * env.n_substeps / elapsed,
        "model_policy_init_s": initialization, "reset_jit_s": reset_jit,
        "first_cycle_jit_s": first_cycle_jit, "next_cycle_jit_s": next_cycle_jit,
        "velocity_jit_s": velocity_jit,
        "standalone_actor_jit_s": actor_jit,
        "peak_rss_mib": peak_rss, "control": timing(cycle_times),
        "standalone_jax_inference": timing(actor_times),
        "motion": motion(qpos, velocity, args.command, done),
        "actor_replay_max_abs_error": actor_error,
        "first_control_target_max_abs_error_rad": first_ctrl_error,
        "first_cycle_qpos_max_abs_error": first_qpos_error,
        "native_comparison": native,
    }, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
