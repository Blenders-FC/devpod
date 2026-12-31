"""Run native simulators on one shared deterministic 50 Hz target sequence."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tarfile
import tempfile
import xml.etree.ElementTree as ET

import mujoco as mj
import numpy as np
import yaml

EVIDENCE = Path(__file__).resolve().parent / "evidence"
TESTS = ["r_hip_pitch", "r_knee", "r_ank_pitch", "r_sho_pitch"]


def inputs(mode):
    model = ET.parse(EVIDENCE / "feet.xml")
    key = model.find(".//key[@name='stand_bent_knees']")
    pose = np.fromstring(key.get("qpos"), sep=" ")[7:]
    names = [a.get("joint") for a in model.findall("actuator/position")]
    config = yaml.safe_load((EVIDENCE / "robotis_op3_gazebo_config.yaml").read_text())
    assert config["controller_manager"]["ros__parameters"]["update_rate"] == 500
    order = config["robotis_op3_position"]["ros__parameters"]["joints"]
    nominal = pose[[names.index(j) for j in order]]
    frames, blocks = [], []

    def block(kind, count, joint="", freq=0, delta=0):
        start = len(frames)
        values = np.tile(nominal, (count, 1))
        if joint:
            values[:, order.index(joint)] += delta
        frames.extend(values)
        if kind != "hold":
            blocks.append(dict(kind=kind, joint=joint, hz=freq, start=start, end=len(frames)))

    block("hold", 100)
    for joint in TESTS:
        block("step", 75, joint, delta=0.06)
        block("hold", 50)
        if mode == "smoke":
            break
        for hz in ([2] if mode == "gravity" else [.5, 1, 2, 3, 4]):
            # Two seconds to settle, then four full seconds for the fit.
            block("sine", 300, joint, hz, .06*np.sin(2*np.pi*hz*np.arange(300)/50))
            block("hold", 50)
    with tarfile.open(EVIDENCE / "trials.tar.gz") as archive:
        stream = archive.extractfile("op3-stop6/forward-1/frames.jsonl")
        header = json.loads(next(stream))
        assert header["controller_joints"] == order
        walk = [row for row in map(json.loads, stream) if row["action"] is not None]
    assert len(walk) == 277 and np.allclose(np.diff([r["t"] for r in walk]), .02)
    block("replay", len(walk))
    frames[-len(walk):] = [r["targets"] for r in walk]
    block("hold", 50)
    command = np.array(frames)
    assert np.max(abs(command-nominal)) <= .300001
    return order, nominal, command, blocks


def strip(tree, tags):
    for parent in list(tree.iter()):
        for child in list(parent):
            if child.tag in tags:
                parent.remove(child)


def gazebo(work, names, q0, command, gravity):
    urdf = ET.parse(EVIDENCE / "op3.urdf")
    for joint in urdf.findall("ros2_control/joint"):
        joint.find(".//param[@name='initial_value']").text = str(q0[names.index(joint.get("name"))])
    urdf.write(work / "fixture.urdf")
    model = ET.parse(EVIDENCE / "expanded.sdf").find("model")
    strip(model, {"visual", "collision", "sensor", "plugin"})
    fixed = ET.SubElement(model, "joint", name="support", type="fixed")
    ET.SubElement(fixed, "parent").text = "world"
    ET.SubElement(fixed, "child").text = "base"
    ET.SubElement(model, "plugin", filename="libresponse.so", name="Response")
    sdf = ET.fromstring(f"""<sdf version="1.11"><world name="bench">
      <physics name="native" type="ignored"><max_step_size>0.001</max_step_size>
      <real_time_factor>0</real_time_factor></physics><gravity>0 0 {gravity}</gravity>
      <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
      </world></sdf>""")
    sdf.find("world").append(model)
    ET.ElementTree(sdf).write(work / "fixture.sdf")
    np.savetxt(work / "input.txt", command, header=" ".join(names), comments="", fmt="%.17g")
    env = dict(os.environ, GZ_PARTITION=f"op3_fixture_{os.getpid()}", ROS_DOMAIN_ID="196",
               ROS_AUTOMATIC_DISCOVERY_RANGE="OFF", ROS_STATIC_PEERS="")
    for args in (["gz", "sdf", "-k", "fixture.sdf"],
                 ["gz", "sim", "-s", "-r", "-v", "4", "--iterations", str(len(command)*20),
                  "fixture.sdf"]):
        subprocess.run(args, cwd=work, env=env, check=True, timeout=300)
    rows = np.fromfile(work/"gazebo.bin", dtype=np.float64).reshape(-1, 103)
    assert len(rows) == len(command)*20, rows.shape
    t = rows[:, 0]
    print("GZ first ticks", t[:4], "base error", abs(rows[:, -2:]).max(axis=0))
    assert np.allclose(t, np.arange(1, len(rows)+1)*.001, rtol=0, atol=1e-10)
    assert abs(rows[:, -2:]).max() < 1e-9
    target, velocity_cmd = rows[:, 1:41:2], rows[:, 2:41:2]
    q, dq, wrench = rows[:, 41:101:3], rows[:, 42:101:3], rows[:, 43:101:3]
    # Check read cadence independently against the recorded velocity port.
    feedback = np.vstack([q0, q[1::2][:-1]]).repeat(2, axis=0)
    residual = np.max(abs(velocity_cmd - 7.5*(target-feedback)))
    print("velocity command check", residual, "first post-step q delta/dq", max(abs(q[0]-q0)), max(abs(dq[0])))
    # Both integrators report post-step q. Undo the first position increment
    # to check the reset itself even if gravity accelerated the joints.
    assert residual < 1e-9 and max(abs(q[0]-.001*dq[0]-q0)) < 1e-10
    return dict(t=t, apply=t[::20]-.001, target=target, q=q, dq=dq, velocity_cmd=velocity_cmd,
                wrench=wrench, base_error=rows[:, -2:])


def mujoco(names, q0, command, gravity):
    tree = ET.parse(EVIDENCE / "feet.xml")
    strip(tree, {"freejoint", "geom", "asset", "sensor", "keyframe", "camera", "light"})
    tree.find("worldbody/body").set("pos", "0 0 0")
    tree.find("option").set("gravity", f"0 0 {gravity}")
    model = mj.MjModel.from_xml_string(ET.tostring(tree.getroot(), encoding="unicode"))
    model.opt.ccd_iterations = 10
    assert model.nq == model.nu == 20 and model.opt.timestep == .004
    idx = np.array([model.joint(n).id for n in names])
    assert np.array_equal(model.actuator_trnid[:, 0], np.arange(20))
    assert np.allclose(model.actuator_gainprm[:, 0], 21.1)
    assert np.allclose(model.actuator_forcerange, [-5, 5]) and model.actuator_forcelimited.all()
    assert np.allclose(model.dof_damping, 1.084) and np.allclose(model.dof_armature, .045)
    assert np.allclose(model.dof_frictionloss, .03)
    data = mj.MjData(model)
    data.qpos[idx] = q0
    data.ctrl[idx] = q0
    mj.mj_forward(model, data)
    assert not data.qvel.any()
    rows = {k: [] for k in ("t", "apply", "target", "q", "dq", "effort", "gravity_bias")}
    for values in command:
        rows["apply"].append(data.time)
        data.ctrl[idx] = values
        for _ in range(5):
            mj.mj_step(model, data)
            rows["t"].append(data.time)
            for name, signal in (("target", data.ctrl), ("q", data.qpos), ("dq", data.qvel),
                                 ("effort", data.actuator_force), ("gravity_bias", data.qfrc_bias)):
                rows[name].append(signal[idx])
    return {k: np.asarray(v) for k, v in rows.items()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["smoke", "supported", "gravity"])
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    order, nominal, command, blocks = inputs(args.mode)
    gravity = -9.8 if args.mode == "gravity" else 0.
    args.output.mkdir(exist_ok=False, parents=True)
    (args.output/"segments.json").write_text(json.dumps(blocks, indent=2)+"\n")
    issue = np.arange(len(command))*.02
    np.savez_compressed(args.output/"command.npz", names=order, q0=nominal, dq0=np.zeros(20),
                        gravity=gravity, issue=issue, command=command)
    with tempfile.TemporaryDirectory() as tmp:
        for engine, repeat in (("mujoco", 5), ("gazebo", 20)):
            if engine == "gazebo":
                data = gazebo(Path(tmp), order, nominal, command, gravity)
            else:
                data = mujoco(order, nominal, command, gravity)
            assert max(abs(data["q"][0]-(.02/repeat)*data["dq"][0]-nominal)) < 1e-10
            assert all(np.isfinite(v).all() for v in data.values())
            assert np.array_equal(data["target"], command.repeat(repeat, axis=0))
            assert np.max(abs(data["apply"]-issue)) < 1e-8
            assert np.max(abs(data["t"]-np.arange(1, len(data["t"])+1)*(.02/repeat))) < 1e-8
            np.savez_compressed(args.output/f"{engine}.npz", **data)
            print(engine, len(data["t"]), "native samples, inputs and timestamps verified")


if __name__ == "__main__":
    main()
