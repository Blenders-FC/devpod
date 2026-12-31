"""RL-FIDELITY-009 fixed-base replay with independent physical force channels."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

import numpy as np
from op3_reference_actuator import reference_model

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/"RL-FIDELITY-009"
sys.path.insert(0, str(OLD))
import run as frozen


def scenarios(mode):
    if mode in ("supported", "gravity", "smoke"):
        return frozen.inputs(mode)
    names, pose, _, _ = frozen.inputs("smoke")
    command = np.tile(pose, (600, 1))
    blocks = []
    for i, name in enumerate(frozen.TESTS):
        j = names.index(name)
        t = np.arange(300)/50
        command[100:400, j] += (.05*np.sin(2*np.pi*.83*t+i) +
                               .032*np.sin(2*np.pi*2.37*t+.7*i) +
                               .016*np.sin(2*np.pi*3.61*t))
        command[450:475, j] += .26
        command[500:525, j] -= .26
    for kind, a, b in (("held", 100, 400), ("saturation", 450, 550)):
        blocks.append(dict(kind=kind, start=a, end=b, hz=0, joint=""))
    return names, pose, command, blocks


def generate(path, names, pose, gravity, step):
    xml = reference_model((frozen.EVIDENCE/"op3.urdf").read_text(), step)
    robot = ET.fromstring(xml)
    for joint in robot.findall("ros2_control/joint"):
        joint.find(".//param[@name='initial_value']").text = str(pose[names.index(joint.get('name'))])
    ET.ElementTree(robot).write(path/"fixture.urdf")
    converted = subprocess.check_output(["gz","sdf","-p","fixture.urdf"], cwd=path)
    model = ET.fromstring(converted).find("model")
    frozen.strip(model, {"visual", "collision", "sensor", "plugin"})
    for name in names:
        axis = model.find(f"joint[@name='{name}']/axis/dynamics")
        assert abs(float(axis.findtext("damping"))*step-.045) < 1e-10
        assert float(axis.findtext("friction")) == 0
    fixed = ET.SubElement(model,"joint",name="support",type="fixed")
    ET.SubElement(fixed,"parent").text = "world"
    ET.SubElement(fixed,"child").text = "base"
    ET.SubElement(model,"plugin",filename="libresponse.so",name="Response")
    sdf = ET.fromstring(f"""<sdf version="1.11"><world name="bench">
      <physics name="native" type="ignored"><max_step_size>{step}</max_step_size>
      <real_time_factor>0</real_time_factor></physics><gravity>0 0 {gravity}</gravity>
      <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
      </world></sdf>""")
    sdf.find("world").append(model)
    ET.ElementTree(sdf).write(path/"fixture.sdf")


def candidate(path, names, pose, command, gravity, step):
    generate(path, names, pose, gravity, step)
    repeat = round(.02/step)
    np.savetxt(path/"input.txt", command, header=" ".join(names), comments="", fmt="%.17g")
    env = dict(os.environ, GZ_PARTITION=f"op3_reference_{os.getpid()}", ROS_DOMAIN_ID="194",
               ROS_AUTOMATIC_DISCOVERY_RANGE="OFF", ROS_STATIC_PEERS="")
    count = len(command)*repeat
    for args in (["gz","sdf","-k","fixture.sdf"],
                 ["gz","sim","-s","-r","-v","4","--iterations",str(count),"fixture.sdf"]):
        subprocess.run(args, cwd=path, env=env, check=True, timeout=360)
    rows = np.fromfile(path/"gazebo.bin", dtype=np.float64).reshape(count,183)
    assert np.isfinite(rows).all() and abs(rows[:,-2:]).max() < 1e-9
    t = rows[:,0]
    assert np.max(abs(t-step*np.arange(1,count+1))) < 1e-9
    d = dict(t=t, apply=t[::repeat]-step, base_error=rows[:,-2:])
    for i, name in enumerate(("target","motor","viscous","friction","rotor_bias","composite")):
        d[name] = rows[:,1+i:121:6]
    for i, name in enumerate(("q","dq","wrench")):
        d[name] = rows[:,121+i:181:3]
    assert np.array_equal(command.repeat(repeat, axis=0), d["target"])
    prior = np.vstack([pose,d["q"][:-1]])
    v = np.vstack([np.zeros(20),d["dq"][:-1]])
    assert abs(d["q"]-prior-step*d["dq"]).max() < 1e-9
    assert abs(d["motor"]).max() <= 5
    assert abs(d["motor"]-np.clip(21.1*(d["target"]-prior),-5,5)).max() < 1e-9
    assert abs(d["viscous"]+1.084*v).max() < 1e-9
    assert abs(d["friction"]).max() <= .03 and (d["friction"]*v).max() <= 0
    assert abs(d["rotor_bias"]-.045/step*v).max() < 1e-9
    assert abs(d["composite"]-sum(d[k] for k in ("motor","viscous","friction","rotor_bias"))).max() < 1e-9
    print(count,"steps verified, peak motor, speed, composite",
          *[abs(d[k]).max() for k in ("motor","dq","composite")])
    return d


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("case",choices=["smoke","supported","gravity","extra"])
    parser.add_argument("out",type=Path)
    parser.add_argument("--half-step",action="store_true")
    args = parser.parse_args()
    names, pose, command, blocks = scenarios(args.case)
    gravity = -9.8 if args.case=="gravity" else 0.
    args.out.mkdir(exist_ok=False, parents=True)
    if args.case in ("supported","gravity"):
        with np.load(OLD/"raw"/args.case/"command.npz") as ref:
            assert np.array_equal(command,ref["command"]) and list(ref["names"]) == names
    np.savez_compressed(args.out/"command.npz", names=names, command=command, q0=pose,
                        issue=np.arange(len(command))*.02, gravity=gravity)
    (args.out/"segments.json").write_text(json.dumps(blocks,indent=2)+"\n")
    with tempfile.TemporaryDirectory() as tmp:
        data = candidate(Path(tmp),names,pose,command,gravity,.0005 if args.half_step else .001)
        np.savez_compressed(args.out/"reference.npz",**data)
    if args.case=="extra" and not args.half_step:
        np.savez_compressed(args.out/"mujoco.npz",**frozen.mujoco(names,pose,command,gravity))
        # Separate unmodified 009 plugin for new inputs.
        os.environ["GZ_SIM_SYSTEM_PLUGIN_PATH"] = os.environ["BASELINE_PLUGIN"]
        with tempfile.TemporaryDirectory() as tmp:
            np.savez_compressed(args.out/"gazebo.npz",
                                **frozen.gazebo(Path(tmp),names,pose,command,gravity))


if __name__ == "__main__":
    main()
