"""Single-robot native MuJoCo benchmark. Run each mode in a fresh process."""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import resource
import threading
from time import perf_counter

import mujoco
import numpy as np
from rl_walking_policy.policy import NumpyPolicy


class Walker:
    def __init__(self, xml_dir, menagerie, checkpoint, command):
        # Match Playground's VFS insertion and basename precedence exactly.
        robot = menagerie / "robotis_op3"
        assets = {}
        for directory, pattern in (
            (xml_dir, "*.xml"),
            (robot, "*.xml"),
            (robot / "assets", "*"),
            (robot / "assets" / "simplified_convex", "*"),
        ):
            assets.update({p.name: p.read_bytes() for p in directory.glob(pattern) if p.is_file()})
        scene = xml_dir / "scene_mjx_feetonly.xml"
        model = mujoco.MjModel.from_xml_string(scene.read_text(), assets)
        # Apply the reference's runtime overrides before constructing MjData.
        model.opt.timestep = 0.004
        model.opt.ccd_iterations = 10
        model.dof_damping[6:] = 1.084
        model.actuator_gainprm[:, 0] = 21.1
        model.actuator_biasprm[:, 1] = -21.1
        model.vis.global_.offwidth = 3840
        model.vis.global_.offheight = 2160
        self.model = model
        self.data = mujoco.MjData(model)
        self.policy = NumpyPolicy.load(checkpoint)
        spec = self.policy.spec
        self.dt = 0.02
        self.substeps = 5
        self.initial_qpos = model.keyframe("stand_bent_knees").qpos.astype(np.float32)
        self.pose = self.initial_qpos[7:]
        self.lower, self.upper = model.actuator_ctrlrange.astype(np.float32).T
        names = tuple(model.actuator(i).name for i in range(model.nu))
        if (model.nq != 27 or model.nv != 26 or names != spec.actuator_names
                or spec.obs_history != 3 or not np.isclose(spec.ctrl_dt, self.dt)
                or not np.isclose(spec.action_scale, 0.3)
                or not np.allclose(self.pose, spec.default_pose)
                or not np.allclose(self.lower, spec.ctrl_lower)
                or not np.allclose(self.upper, spec.ctrl_upper)):
            raise ValueError("MJCF does not match the OP3 policy contract")
        self.command = np.asarray(command, dtype=np.float32)
        self.torso = model.body("body_link").id
        self.gyro = self.data.sensor("gyro").data
        self.up = self.data.sensor("upvector").data
        self.linvel = self.data.sensor("local_linvel").data
        self.obs = np.zeros(147, np.float32)
        self.previous_action = np.zeros(20, np.float32)
        self.reset()

    def reset(self):
        mujoco.mj_resetData(self.model, self.data)
        self.data.qpos[:] = self.initial_qpos
        mujoco.mj_forward(self.model, self.data)
        self.obs.fill(0)
        self.previous_action.fill(0)
        self.observe()

    def observe(self):
        self.obs[49:] = self.obs[:-49]
        self.obs[:3] = self.gyro
        self.obs[3:6] = self.up
        self.obs[6:9] = self.command
        self.obs[9:29] = self.data.qpos[7:].astype(np.float32) - self.pose
        self.obs[29:49] = self.previous_action
        np.clip(self.obs[:49], -100, 100, out=self.obs[:49])

    def walk(self):
        start = perf_counter()
        action = self.policy.act(self.obs)
        inference = perf_counter() - start
        self.data.ctrl[:] = np.clip(self.pose + np.float32(0.3) * action, self.lower, self.upper)
        physics = self.step()
        # Reference constructs the new frame before changing last_act.
        self.observe()
        self.previous_action[:] = action
        joints = self.data.qpos[7:]
        done = (self.up[2] < 0.85 or self.data.xpos[self.torso, 2] < 0.21
                or np.any(joints < self.lower) or np.any(joints > self.upper))
        return inference, physics, bool(done)

    def step(self):
        start = perf_counter()
        mujoco.mj_step(self.model, self.data, nstep=self.substeps)
        return perf_counter() - start


def timing(samples):
    if len(samples) == 0:
        return None
    return {"mean_ms": float(np.mean(samples) * 1000),
            "p95_ms": float(np.percentile(samples, 95) * 1000)}


def rss_mib():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def motion(qpos, velocities, command, done):
    qpos = np.asarray(qpos)
    velocities = np.asarray(velocities)
    return {
        "terminated": done,
        "final_xyz_m": qpos[-1, :3].tolist(),
        "min_base_z_m": float(qpos[:, 2].min()),
        "mean_body_velocity": velocities.mean(axis=0).tolist(),
        "body_velocity_rmse": np.sqrt(np.mean((velocities - command) ** 2, axis=0)).tolist(),
    }


def profile(walker, mode, cycles, render_every, stack):
    model, data = walker.model, walker.data
    viewer = renderer = camera = None
    init = perf_counter()
    if mode == "viewer":
        from mujoco import viewer as viewer_api

        # On Linux, wait for the passive viewer's background thread to release
        # GLFW before interpreter shutdown. Exclude cleanup from throughput.
        existing_threads = set(threading.enumerate())
        handle = viewer_api.launch_passive(model, data)
        for thread in set(threading.enumerate()) - existing_threads:
            stack.callback(thread.join)
        viewer = stack.enter_context(handle)
        with viewer.lock():
            viewer.cam.type = mujoco.mjtCamera.mjCAMERA_TRACKING
            viewer.cam.trackbodyid = walker.torso
            viewer.cam.distance = 1.5
    elif mode == "rgb":
        renderer = stack.enter_context(mujoco.Renderer(model, height=480, width=640))
        camera = mujoco.MjvCamera()
        camera.type = mujoco.mjtCamera.mjCAMERA_TRACKING
        camera.trackbodyid = walker.torso
        camera.distance = 1.5
    render_init = perf_counter() - init

    def draw():
        if viewer:
            viewer.sync()
        elif renderer:
            renderer.update_scene(data, camera=camera)
            return renderer.render()

    # Warm first calls and first frame separately. Reset to the original state.
    start = perf_counter()
    if mode == "physics":
        data.ctrl[:] = walker.pose
        walker.step()
    else:
        walker.walk()
    image = draw()
    walker.reset()
    if mode == "physics":
        data.ctrl[:] = walker.pose
    warmup = perf_counter() - start
    records, renders, qpos, velocities = [], [], [], []
    done = False
    start = perf_counter()
    for index in range(cycles):
        if viewer and not viewer.is_running():
            break
        cycle_start = perf_counter()
        if mode == "physics":
            inference, physics = 0, walker.step()
        else:
            inference, physics, done = walker.walk()
        records.append((inference, physics, perf_counter() - cycle_start))
        if (viewer or renderer) and index % render_every == 0:
            frame_start = perf_counter()
            image = draw()
            renders.append(perf_counter() - frame_start)
        qpos.append(data.qpos.copy())
        velocities.append([*walker.linvel[:2], walker.gyro[2]])
        if done:
            break
    wall = perf_counter() - start
    if not records:
        raise RuntimeError("No control cycles completed")
    count = len(records)
    inference, physics, control = np.asarray(records).T
    result = {
        "mode": mode, "command": walker.command.tolist(), "cycles": count,
        "sim_s": count * walker.dt, "steady_wall_s": wall,
        "rtf": count * walker.dt / wall,
        "physics_steps_per_s": count * walker.substeps / wall,
        "inference": None if mode == "physics" else timing(inference),
        "physics_per_cycle": timing(physics), "control": timing(control),
        "render_calls": len(renders), "render_per_call": timing(renders),
        "render_wall_fraction": sum(renders) / wall,
        "render_init_s": render_init, "warmup_s": warmup, "peak_rss_mib": rss_mib(),
    }
    if image is not None:
        result["rgb_shape"] = list(image.shape)
        result["rgb_range"] = [int(image.min()), int(image.max())]
    if mode != "physics":
        result["motion"] = motion(qpos, velocities, walker.command, done)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("xml-dir", "menagerie", "policy"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    parser.add_argument("--mode", choices=("physics", "policy", "viewer", "rgb"), default="policy")
    parser.add_argument("--cycles", type=int, default=500)
    parser.add_argument("--command", nargs=3, type=float, default=[0.4, 0, 0])
    parser.add_argument("--render-every", type=int)
    args = parser.parse_args()
    render_every = args.render_every if args.render_every is not None else (2 if args.mode == "rgb" else 1)
    if args.cycles < 1 or render_every < 1 or not np.isfinite(args.command).all():
        parser.error("cycles and render-every must be positive and the command finite")
    started = perf_counter()
    walker = Walker(args.xml_dir, args.menagerie, args.policy, args.command)
    initialized = perf_counter() - started
    with ExitStack() as stack:
        result = profile(walker, args.mode, args.cycles, render_every, stack)
    result["model_policy_init_s"] = initialized
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
