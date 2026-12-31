"""Pinned-runtime scene, noninteraction and deterministic reset fixtures."""
import json
import math
from pathlib import Path
import sys
from xml.etree import ElementTree as ET

import mujoco
import numpy as np

PACKAGE = Path("src/ROBOTIS-OP3-Simulations/op3_mujoco_ros2")
RUNTIME = PACKAGE.parent / ".native-runtime/op3_mujoco_runtime"
sys.path[:0] = [str(PACKAGE), str(RUNTIME)]

import benchmark
from soccer_scene import BALL_GEOM, FEET, SoccerWalker, compose_soccer

ASSETS = (
    RUNTIME / "models/playground/locomotion/op3/xmls",
    RUNTIME / "models/mujoco_menagerie",
    RUNTIME / "policies/baseline/policy.npz",
)


def soccer(command=(0, 0, 0), **options):
    defaults = {
        "robot_pose": [0, 0, 0], "ball_position": None,
        "radius": 0.11, "mass": 0.162, "inertia": None,
        "friction": [0.5, 0.005, 0.0001], "solref": [0.02, 1],
    }
    return SoccerWalker(benchmark, *ASSETS, command, **(defaults | options))


def check_model(walker, native):
    a, b = walker.model, native.model
    assert (a.nq, a.nv, a.nu, a.nmesh) == (34, 32, 20, 48)
    assert np.array_equal(a.keyframe("stand_bent_knees").qpos[walker.robot_positions], b.keyframe("stand_bent_knees").qpos)
    assert sum(a.geom_type == mujoco.mjtGeom.mjGEOM_PLANE) == 1
    assert all(a.geom_contype[i] == a.geom_conaffinity[i] == 0
               for i in range(a.ngeom) if a.geom(i).name.startswith("soccer_"))
    body_properties = ("body_mass", "body_inertia", "body_pos", "body_quat", "body_ipos", "body_iquat")
    for prop in body_properties:
        np.testing.assert_array_equal(getattr(a, prop)[:b.nbody], getattr(b, prop))
    for prop in ("geom_type", "geom_size", "geom_pos", "geom_quat", "geom_friction", "geom_contype",
                 "geom_conaffinity", "geom_condim", "geom_solimp", "geom_solref", "geom_priority",
                 "geom_margin", "geom_gap"):
        np.testing.assert_array_equal(getattr(a, prop)[:b.ngeom], getattr(b, prop))
    for prop in ("dof_damping", "dof_armature", "dof_frictionloss"):
        np.testing.assert_array_equal(getattr(a, prop)[walker.robot_velocities], getattr(b, prop))
    for prop in ("actuator_gainprm", "actuator_biasprm", "actuator_ctrlrange", "actuator_forcerange",
                 "sensor_adr", "sensor_dim"):
        np.testing.assert_array_equal(getattr(a, prop), getattr(b, prop))
    for prop in ("timestep", "gravity", "solver", "integrator", "iterations", "ls_iterations",
                 "ccd_iterations", "cone", "disableflags", "enableflags", "tolerance"):
        np.testing.assert_array_equal(getattr(a.opt, prop), getattr(b.opt, prop))

    assert a.npair == 5
    pairs = {frozenset(a.geom(int(i)).name for i in (x, y)) for x, y in zip(a.pair_geom1, a.pair_geom2)}
    assert pairs == {frozenset((BALL_GEOM, geom)) for geom in ("floor", *FEET)}
    for i in range(a.npair):
        assert a.pair_dim[i] == 6
        np.testing.assert_array_equal(a.pair_friction[i], [0.50, 0.50, 0.005, 0.0001, 0.0001])
        np.testing.assert_array_equal(a.pair_solref[i], [0.02, 1.0])
    ball = a.body("soccer_ball")
    assert ball.mass[0] == 0.162 and a.geom(BALL_GEOM).size[0] == 0.11
    np.testing.assert_allclose(ball.inertia, [0.00078408] * 3, atol=1e-15, rtol=0)
    resized = soccer(radius=0.12, mass=0.20)
    np.testing.assert_allclose(resized.model.body("soccer_ball").inertia, [0.4 * 0.2 * 0.12**2] * 3)
    custom = soccer(inertia=[0.0008, 0.0009, 0.001], friction=[0.4, 0.003, 0.0002], solref=[0.03, 1.2])
    np.testing.assert_allclose(custom.model.body("soccer_ball").inertia, [0.0008, 0.0009, 0.001])
    np.testing.assert_allclose(custom.model.pair_friction[0], [0.4, 0.4, 0.003, 0.0002, 0.0002])
    np.testing.assert_allclose(custom.model.pair_solref[0], [0.03, 1.2])


def check_resets(walker):
    def snapshot():
        return tuple(array.copy() for array in (walker.data.qpos, walker.data.qvel, walker.data.ctrl,
                                                 walker.obs, walker.previous_action, walker.command))

    start = snapshot()
    after_replay = []
    for _ in range(2):
        for _ in range(50):
            assert not walker.walk()[2]
        after_replay.append(snapshot())
        walker.reset(walker.default_robot, walker.default_ball, keep_time=False)
        assert walker.data.time == 0 and walker.episode_start == 0
        for expected, actual in zip(start, snapshot()):
            np.testing.assert_array_equal(expected, actual)
    for expected, actual in zip(*after_replay):
        np.testing.assert_array_equal(expected, actual)

    for robot, ball in (
        ((float("nan"), 0, 0), None), (None, (0.6, 0, 0.05, 0)),
        ((0, 0, 0), (0, 0, 0.13, 0)), (None, (20, 0, 0.12, 0)),
    ):
        before = snapshot()
        try:
            walker.reset(robot, ball)
        except ValueError:
            pass
        else:
            raise AssertionError("Invalid reset was accepted")
        for expected, actual in zip(before, snapshot()):
            np.testing.assert_array_equal(expected, actual)

    walker.data.qvel[walker.ball_qvel] = [1, 0, 0, 0, 1, 1]
    walker.reset(ball=(1.0, 0.4, 0.11, 0.3))
    np.testing.assert_array_equal(walker.data.qvel[walker.ball_qvel], [0] * 6)
    np.testing.assert_array_equal(walker.data.qpos[walker.ball_qpos[:3]], [1.0, 0.4, 0.11])
    walker.reset(robot=(0.5, -0.5, 0.6))
    np.testing.assert_array_equal(walker.data.qvel[walker.robot_velocities], [0] * 26)
    assert abs(np.linalg.norm(walker.data.qpos[walker.robot_qpos[3:]]) - 1.0) < 1e-12
    assert not walker.previous_action.any() and not walker.obs[49:].any() and not walker.command.any()


def check_ball_resistance():
    front = soccer()
    np.testing.assert_allclose(front.default_ball[:3], [0.50, 0, 0.112], atol=1e-12)
    rotated = soccer(robot_pose=[0.3, -0.4, math.pi / 2])
    np.testing.assert_allclose(rotated.default_ball[:3], [0.3, 0.1, 0.112], atol=1e-12)
    rotated.reset(ball=(1, 1, 0.12, 0))
    rotated.reset(ball=rotated.default_ball)
    np.testing.assert_allclose(rotated.data.qpos[rotated.ball_qpos[:3]], rotated.default_ball[:3])

    # Free fall isolates the applied wrench from the contact solver.
    walker = soccer(ball_position=[1, 1, 2], mass=0.20)
    walker.reset(ball=(1, 1, 2, math.pi / 2))
    walker.data.qvel[walker.ball_qvel] = [0.6, 0.8, 0.3, 2, 0, 0]
    walker.apply_ball_resistance()
    np.testing.assert_allclose(walker.data.xfrc_applied[walker.ball_body],
                               [-0.018, -0.024, 0, 0, -0.0016, 0], atol=1e-12)
    walker.walk()
    dt = walker.dt
    linear = walker.data.qvel[walker.ball_qvel[:3]]
    np.testing.assert_allclose(linear, [0.6 * (1 - 0.03 * dt / 0.2),
                                       0.8 * (1 - 0.03 * dt / 0.2), 0.3 - 9.81 * dt], atol=1e-12)
    inertia = float(walker.model.body_inertia[walker.ball_body, 0])
    spin = np.linalg.norm(walker.data.qvel[walker.ball_qvel[3:]])
    np.testing.assert_allclose(spin, 2 * (1 - 0.0008 * 0.004 / inertia)**5, atol=1e-12)

    walker.data.qvel[walker.ball_qvel] = [-0.00005, 0.00004, 0.0, 0, 0, 0]
    walker.walk()
    np.testing.assert_allclose(walker.data.qvel[walker.ball_qvel[:2]], 0, atol=1e-12)
    np.testing.assert_array_equal(walker.data.xfrc_applied[walker.ball_body], np.zeros(6))

    walker.data.qvel[walker.ball_qvel[0]] = 0.8
    walker.apply_ball_resistance()
    assert walker.data.xfrc_applied[walker.ball_body, 0] < 0
    walker.reset(ball=(1, 1, 2, 0))
    np.testing.assert_array_equal(walker.data.xfrc_applied[walker.ball_body], np.zeros(6))

    # Match a rolling initial condition on the floor and compare enabled vs disabled.
    ground_speeds = []
    for force, damping in ((0.03, 0.0008), (0.0, 0.0)):
        trial = soccer(ball_position=[2.8, 2.3, None], rolling_force=force, angular_damping=damping)
        for _ in range(25):
            assert not trial.walk()[2]
        trial.data.qvel[trial.ball_qvel] = [0.8, 0, 0, 0, 0.8 / 0.11, 0]
        for _ in range(25):
            assert not trial.walk()[2]
        assert "floor" in trial.debug_state(False, "sample")["ball_contacts"]
        ground_speeds.append(float(trial.data.qvel[trial.ball_qvel[0]]))
    assert 0 < ground_speeds[0] < ground_speeds[1]
    return {"default_center_m": front.default_ball[:3], "rotated_center_m": rotated.default_ball[:3],
            "airborne_velocity_after_one_policy_step_m_s": linear.tolist(),
            "enabled_ground_speed_after_half_second_m_s": ground_speeds[0],
            "disabled_ground_speed_after_half_second_m_s": ground_speeds[1]}


def check_visual_control():
    """Observe physics with identical controls and soccer visuals but no added DOFs."""
    scene_text, assets = compose_soccer(*ASSETS[:2], 0.11, 0.162, [0.00078408] * 3,
                                       [0.5, 0.005, 0.0001], [0.02, 1], [2.8, 2.3, 0.112])
    scene = ET.fromstring(scene_text)
    scene.remove(scene.find("contact"))
    world = scene.find("worldbody")
    world.remove(world.find("body[@name='soccer_ball']"))
    robot = ET.fromstring(assets["op3_mjx_feetonly.xml"])
    for key in robot.findall("keyframe/key"):
        key.set("qpos", " ".join(key.get("qpos").split()[:-7]))
    assets["op3_mjx_feetonly.xml"] = ET.tostring(robot)
    model = mujoco.MjModel.from_xml_string(ET.tostring(scene, encoding="unicode"), assets)
    ref = benchmark.Walker(*ASSETS, [0.4, 0, 0])
    model.opt.ccd_iterations = ref.model.opt.ccd_iterations
    model.dof_damping[:] = ref.model.dof_damping
    model.actuator_gainprm[:] = ref.model.actuator_gainprm
    model.actuator_biasprm[:] = ref.model.actuator_biasprm
    data = mujoco.MjData(model)
    data.qpos[:] = ref.initial_qpos
    mujoco.mj_forward(model, data)
    for _ in range(500):
        assert not ref.walk()[2]
        data.ctrl[:] = ref.data.ctrl
        mujoco.mj_step(model, data, nstep=ref.substeps)
        np.testing.assert_array_equal(data.qpos, ref.data.qpos)
        np.testing.assert_array_equal(data.qvel, ref.data.qvel)


def probe_noninteraction(command):
    low = soccer(command, ball_position=[2.8, 2.3, None])
    high = soccer(command, ball_position=[2.8, 2.3, 1000])
    ref = benchmark.Walker(*ASSETS, command)
    maxima = np.zeros(4)
    first = None
    for cycle in range(1, 501):
        states = [(w.walk()[2], w.debug_state(False, "sample")) for w in (low, high)]
        assert not ref.walk()[2] and not any(fall for fall, _ in states)
        assert states[1][1]["ball_contacts"] == []
        assert set(states[0][1]["ball_contacts"]) <= {"floor"}
        for left, right in ((low.previous_action, high.previous_action),
                            (low.data.qpos[low.robot_positions], high.data.qpos[high.robot_positions])):
            np.testing.assert_array_equal(left, right)
        delta = np.array([
            np.max(abs(low.previous_action - ref.previous_action)),
            np.max(abs(low.data.qpos[low.robot_positions[7:]] - ref.data.qpos[7:])),
            np.max(abs(low.data.qpos[low.robot_qpos[:3]] - ref.data.qpos[:3])),
            np.max(abs(low.data.xquat[low.torso] - ref.data.xquat[ref.torso])),
        ])
        maxima = np.maximum(maxima, delta)
        if first is None and np.any(delta):
            first = {"cycle": cycle, "difference": delta.tolist()}
    assert np.all(maxima < [2e-4, 1e-4, 1e-5, 1e-5]), maxima
    assert abs(states[0][1]["ball_position"][2] - 0.11) < 1e-4
    assert np.linalg.norm(states[0][1]["ball_linear_velocity"]) < 1e-9
    return {"max": maxima.tolist(), "first": first, "settled_ball": states[0][1]["ball_position"]}


def check_contact():
    results = {}
    for sign, side in ((1, "left"), (-1, "right")):
        ball = [0.27, sign * 0.07, None]
        walker = soccer((0.4, 0, 0), ball_position=ball)
        first = None
        contacts = set()
        for cycle in range(1, 51):
            fallen = walker.walk()[2]
            measured = walker.debug_state(fallen, "sample")
            current = set(measured["ball_contacts"])
            contacts.update(current)
            if first is None and current.difference({"floor"}):
                first = cycle
            if fallen:
                break
        displacement = np.array(measured["ball_position"][:2]) - ball[:2]
        assert "floor" in contacts and {f"{side[0]}_foot1", f"{side[0]}_foot2"} <= contacts
        assert first and np.linalg.norm(displacement) > 0.03
        results[side] = {"initial_ball_m": ball, "command": [0.4, 0, 0], "cycles": cycle,
                         "first_foot_contact_cycle": first, "contacts": sorted(contacts),
                         "ball_xy_displacement_m": displacement.tolist(), "fell": fallen}
    return results


def main():
    baseline = benchmark.Walker(*ASSETS, [0, 0, 0])
    walker = soccer()
    check_model(walker, baseline)
    check_resets(walker)
    check_visual_control()
    results = {"model_checked": True, "offline_resets": True, "visual_only_exact_500_cycles": True,
               "bounds": {"qpos": [0, 7, 27, 34], "qvel": [0, 6, 26, 32]},
               "noninteraction_controls": {
                   name: probe_noninteraction(command)
                   for name, command in (("forward", [0.4, 0, 0]), ("turn", [0.25, 0, 0.25]), ("zero", [0, 0, 0]))
               },
               "foot_contact": check_contact(), "ball_resistance": check_ball_resistance()}
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
