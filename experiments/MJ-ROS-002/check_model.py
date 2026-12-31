"""Check the native-to-URDF model and sensor sampling in the pinned venv."""
import argparse
import json
import math
from pathlib import Path
import sys
from types import SimpleNamespace
from xml.etree import ElementTree

import mujoco
import numpy as np

sys.path.append(str(Path(sys.base_prefix) / "lib/python3/dist-packages"))
SIMULATIONS = Path("src/ROBOTIS-OP3-Simulations")
sys.path.insert(0, str(SIMULATIONS / "op3_mujoco_ros2"))
sys.path.insert(0, str(SIMULATIONS / ".native-runtime/op3_mujoco_runtime"))

from benchmark import Walker
from state_publication import ImuMeasurements, JOINT_NAMES, StatePublication, stamp_from_seconds


def rotation(axis, angle):
    x, y, z = axis
    skew = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + math.sin(angle) * skew + (1 - math.cos(angle)) * (skew @ skew)


def numbers(joint, tag, attribute):
    return np.fromstring(joint.find(tag).get(attribute), sep=" ")


def fk(joints, coordinates):
    poses = {"base": (np.zeros(3), np.eye(3))}
    # Xacro emits joints in parent-first order.
    for joint in joints:
        parent, child = (joint.find(tag).get("link") for tag in ("parent", "child"))
        p, r = poses[parent]
        xyz = numbers(joint, "origin", "xyz")
        roll, pitch, yaw = numbers(joint, "origin", "rpy")
        origin = rotation((0, 0, 1), yaw) @ rotation((0, 1, 0), pitch) @ rotation((1, 0, 0), roll)
        name = joint.get("name")
        if name in coordinates:
            origin = origin @ rotation(numbers(joint, "axis", "xyz"), coordinates[name])
        poses[child] = (p + r @ xyz, r @ origin)
    return poses


def angle_error(left, right):
    delta = left.T @ right
    sine = 0.5 * np.linalg.norm([delta[2, 1] - delta[1, 2], delta[0, 2] - delta[2, 0], delta[1, 0] - delta[0, 1]])
    return math.atan2(sine, 0.5 * (np.trace(delta) - 1.0))


def check_mapping(model, joints):
    revolute = [joint for joint in joints if joint.get("type") == "revolute"]
    assert tuple(joint.get("name") for joint in revolute) == JOINT_NAMES
    result = {}
    for joint in revolute:
        name = joint.get("name")
        i = model.joint(name).id
        body = int(model.jnt_bodyid[i])
        qpos = int(model.jnt_qposadr[i])
        qvel = int(model.jnt_dofadr[i])
        assert qpos >= 7 and qvel >= 6 and model.qpos0[qpos] == 0
        assert model.body(body).name == joint.find("child").get("link")
        assert model.body(int(model.body_parentid[body])).name == joint.find("parent").get("link")
        np.testing.assert_array_equal(model.jnt_axis[i], numbers(joint, "axis", "xyz"))
        np.testing.assert_array_equal(model.body_pos[body], numbers(joint, "origin", "xyz"))
        np.testing.assert_array_equal(numbers(joint, "origin", "rpy"), [0, 0, 0])
        np.testing.assert_array_equal(model.jnt_pos[i], [0, 0, 0])
        np.testing.assert_array_equal(model.body_quat[body], [1, 0, 0, 0])
        result[name] = {"qpos": qpos, "qvel": qvel, "axis": model.jnt_axis[i].tolist(), "offset_rad": 0.0}
    assert len(result) == len({entry["qpos"] for entry in result.values()}) == len({entry["qvel"] for entry in result.values()}) == 20
    return result


def check_kinematics(walker, joints, mapping):
    model = walker.model
    data = mujoco.MjData(model)
    camera = model.camera("egocentric").id
    body = model.body("body_link").id
    errors = {"link_position_m": 0.0, "link_rotation_rad": 0.0,
              "camera_position_m": 0.0, "camera_optical_rotation_rad": 0.0}
    addresses = [entry["qpos"] for entry in mapping.values()]
    configs = (np.zeros(20), walker.initial_qpos[addresses], 0.25 * np.sin(np.arange(20)),
               0.20 * np.cos(np.arange(20)))
    for config in configs:
        data.qpos[addresses] = config
        mujoco.mj_kinematics(model, data)
        root_p = data.xpos[body]
        root_r = data.xmat[body].reshape(3, 3)
        poses = fk(joints, dict(zip(mapping, config)))
        for name, (p, r) in poses.items():
            if name in ("base", "cam_link", "cam_gazebo_link"):
                continue
            actual = model.body(name).id
            local_p = root_r.T @ (data.xpos[actual] - root_p)
            local_r = root_r.T @ data.xmat[actual].reshape(3, 3)
            errors["link_position_m"] = max(errors["link_position_m"], float(np.linalg.norm(local_p - p)))
            errors["link_rotation_rad"] = max(errors["link_rotation_rad"], angle_error(local_r, r))
        mujoco.mj_camlight(model, data)
        cam_p = root_r.T @ (data.cam_xpos[camera] - root_p)
        # MuJoCo graphics camera looks along -Z with +Y up. ROS optical uses +Z forward and +Y down.
        cam_r = root_r.T @ data.cam_xmat[camera].reshape(3, 3) @ np.diag([1, -1, -1])
        errors["camera_position_m"] = max(errors["camera_position_m"], float(np.linalg.norm(cam_p - poses["cam_link"][0])))
        errors["camera_optical_rotation_rad"] = max(errors["camera_optical_rotation_rad"], angle_error(cam_r, poses["cam_link"][1]))
    assert errors["link_position_m"] < 1e-10 and errors["link_rotation_rad"] < 1e-10
    assert errors["camera_position_m"] < 1e-10 and errors["camera_optical_rotation_rad"] < 1e-6
    return errors


def vec(vector):
    return [vector.x, vector.y, vector.z]


def quat(orientation):
    return [orientation.x, orientation.y, orientation.z, orientation.w]


def check_imu_fixture():
    def make_body(*, fixed=True, quaternion="1 0 0 0"):
        joint = "<freejoint/>" if not fixed else ""
        return mujoco.MjModel.from_xml_string(f"""
            <mujoco><option timestep="0.004"/><worldbody><body name="body_link" quat="{quaternion}">
                {joint}<geom type="sphere" size="0.02" mass="1"/><site name="imu"/>
            </body></worldbody><sensor>
                <gyro name="gyro" site="imu"/><accelerometer name="accelerometer" site="imu"/>
                <framequat name="orientation" objtype="site" objname="imu"/>
            </sensor></mujoco>
        """)

    r = math.sqrt(0.5)
    measurements = []
    for model, force, gyro, orientation in (
        (make_body(), [0, 0, 9.81], [0, 0, 0], [0, 0, 0, 1]),
        (make_body(quaternion=f"{r} {r} 0 0"), [0, 9.81, 0], [0, 0, 0], [r, 0, 0, r]),
        (make_body(fixed=False, quaternion=f"{r} {r} 0 0"), [0, 0, 0], [0, 0, 1.25], [r, 0, 0, r]),
    ):
        data = mujoco.MjData(model)
        if model.nv:
            data.qvel[3:] = gyro
        msg = ImuMeasurements(model, mujoco, np).message(data, stamp_from_seconds(data.time))
        assert msg.header.frame_id == "body_link"
        np.testing.assert_allclose(vec(msg.linear_acceleration), force, atol=1e-10, rtol=0)
        np.testing.assert_allclose(vec(msg.angular_velocity), gyro, atol=1e-10, rtol=0)
        np.testing.assert_allclose(quat(msg.orientation), orientation, atol=1e-10, rtol=0)
        assert abs(np.linalg.norm(quat(msg.orientation)) - 1) < 1e-12
        assert not any(msg.orientation_covariance) and not any(msg.angular_velocity_covariance)
        assert not any(msg.linear_acceleration_covariance)
        measurements.append({"specific_force": vec(msg.linear_acceleration),
                             "gyro": vec(msg.angular_velocity), "orientation_xyzw": quat(msg.orientation)})
    model = make_body(fixed=False)
    data = mujoco.MjData(model)
    data.qvel[5] = 1.25
    mujoco.mj_step(model, data)
    stale_quaternion = data.sensor("orientation").data.copy()
    assert data.time == 0.004
    np.testing.assert_allclose(stale_quaternion, [1, 0, 0, 0], rtol=0, atol=1e-12)
    msg = ImuMeasurements(model, mujoco, np).message(data, stamp_from_seconds(data.time))
    expected = [0, 0, math.sin(1.25 * 0.004 / 2), math.cos(1.25 * 0.004 / 2)]
    np.testing.assert_allclose(quat(msg.orientation), expected, rtol=0, atol=1e-12)
    assert msg.header.stamp.nanosec == 4_000_000
    np.testing.assert_array_equal(stale_quaternion, data.sensor("orientation").data)
    return {"measurements": measurements, "end_of_step_orientation_xyzw": quat(msg.orientation)}


def check_sampling(walker, mapping):
    class Capture:
        def __init__(self):
            self.messages = {}

        def declare_parameter(self, name, default, descriptor):
            return SimpleNamespace(value={"joint_state_hz": 25.0, "imu_hz": 10.0}.get(name, default))

        def create_publisher(self, kind, topic, qos):
            messages = self.messages.setdefault(topic, [])
            return SimpleNamespace(publish=messages.append)

    node = Capture()
    publication = StatePublication(node, walker, mujoco, np)
    data = walker.data
    model = walker.model
    expected = {}
    observed_sensor_difference = 0.0
    assert walker.dt == 0.02 and walker.substeps == 5 and model.opt.timestep == 0.004
    for cycle in range(51):
        if cycle:
            assert not walker.walk()[2]
        k = round(data.time * 1e9)
        expected[k] = (data.qpos.copy(), data.qvel.copy())
        state = (data.qpos.copy(), data.qvel.copy(), data.sensordata.copy(), data.qacc_warmstart.copy(), walker.obs.copy())
        publication.publish(cycle)
        for before, after in zip(state, (data.qpos, data.qvel, data.sensordata, data.qacc_warmstart, walker.obs)):
            np.testing.assert_array_equal(before, after)
        if cycle % 5 == 0:
            scratch = publication.imu.data
            np.testing.assert_array_equal(data.qpos, scratch.qpos)
            np.testing.assert_array_equal(data.qvel, scratch.qvel)
            assert data.time == scratch.time
            observed_sensor_difference = max(observed_sensor_difference,
                                             float(np.linalg.norm(data.sensor("gyro").data - scratch.sensor("gyro").data)))
    assert observed_sensor_difference > 1e-4

    def nsec(stamp):
        return stamp.sec * 10**9 + stamp.nanosec

    assert [nsec(msg.clock) for msg in node.messages["/clock"]] == list(range(0, 1000000001, 20000000))
    assert [nsec(msg.header.stamp) for msg in node.messages["robotis_op3/imu"]] == list(range(0, 1000000001, 100000000))
    for msg, stamp in zip(node.messages["robotis_op3/joint_states"], range(0, 1000000001, 40000000), strict=True):
        assert nsec(msg.header.stamp) == stamp and tuple(msg.name) == JOINT_NAMES and not msg.effort
        pos, vel = expected[stamp]
        np.testing.assert_array_equal(msg.position, [pos[d["qpos"]] for d in mapping.values()])
        np.testing.assert_array_equal(msg.velocity, [vel[d["qvel"]] for d in mapping.values()])
    return observed_sensor_difference


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("urdf", type=Path)
    args = parser.parse_args()
    payload = SIMULATIONS / ".native-runtime/op3_mujoco_runtime"
    walker = Walker(payload / "models/playground/locomotion/op3/xmls",
                    payload / "models/mujoco_menagerie", payload / "policies/baseline/policy.npz", [0.4, 0, 0])
    joints = ElementTree.parse(args.urdf).getroot().findall("joint")
    mapping = check_mapping(walker.model, joints)
    result = {"mapping": mapping, "max_error": check_kinematics(walker, joints, mapping),
              "imu_fixtures": check_imu_fixture(), "max_stale_gyro_difference_rad_s": check_sampling(walker, mapping)}
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
