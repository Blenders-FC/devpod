"""Fixed-base test through the installed controller manager. No policy process."""
import os
from pathlib import Path
import signal
import runpy
from launch import LaunchContext
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.utilities import perform_substitutions
import subprocess as sp
import sys
import tempfile
import time
import xml.etree.ElementTree as ET

import rclpy
from rclpy.qos import qos_profile_sensor_data
from ament_index_python.packages import get_package_share_directory
from sensor_msgs.msg import Imu, JointState
from std_msgs.msg import Float64MultiArray
import xacro
from op3_reference_actuator import reference_model


def run(work, mode):
    desc = Path(get_package_share_directory("op3_description"))
    config = Path(get_package_share_directory("op3_gazebo_ros2"))/"config"
    doc = xacro.process_file(str(desc/"urdf/robotis_op3.urdf.xacro"),
                             mappings={"use_sim":"true"}).toprettyxml(indent="  ")
    # Exercise the installed launch selection, without starting its GUI or PPO.
    launch = config.parent/"launch/robot_sim.launch.py"
    actions = runpy.run_path(str(launch))["generate_launch_description"]().entities
    context = LaunchContext()
    if mode == "reference":
        context.launch_configurations["actuator_backend"] = mode
    next(a for a in actions if isinstance(a, DeclareLaunchArgument)
         and a.name=="actuator_backend").execute(context)
    assert context.launch_configurations["actuator_backend"] == mode
    nodes = next(a for a in actions if isinstance(a, OpaqueFunction)).execute(context)
    spawn = next(n for n in nodes if getattr(n,"node_package",None)=="ros_gz_sim"
                 and perform_substitutions(context,n.cmd[1])=="-string")
    generated = perform_substitutions(context,spawn.cmd[2])
    assert generated == (reference_model(doc) if mode=="reference" else doc)
    doc = generated
    robot = work/"op3.urdf"
    robot.write_text(doc)
    model = ET.fromstring(sp.check_output(["gz","sdf","-p",robot])).find("model")
    for parent in list(model.iter()):
        for item in list(parent):
            if item.tag in ("collision","visual") or item.get("type")=="camera" or (
                    item.get("name")=="gz::sim::systems::Sensors"):
                parent.remove(item)
    support = ET.SubElement(model, "joint", name="support",type="fixed")
    ET.SubElement(support,"parent").text = "world"
    ET.SubElement(support,"child").text = "base"
    sdf = ET.fromstring("""<sdf version='1.11'><world name='check'>
      <physics name='native' type='ignored'><max_step_size>0.001</max_step_size>
      <real_time_factor>1</real_time_factor></physics><gravity>0 0 0</gravity>
      <plugin filename='gz-sim-physics-system' name='gz::sim::systems::Physics'/>
      </world></sdf>""")
    sdf.find("world").append(model)
    world = work/"stack.sdf"
    ET.ElementTree(sdf).write(world)
    children = []
    def start(*args):
        children.append(sp.Popen(args, start_new_session=True))
    def switch(action):
        sp.run(["ros2","control","switch_controllers","--strict","--"+action,
                "robotis_op3_position"],check=True,timeout=20)
    def control(request):
        reply = sp.check_output(["gz","service","-s","/world/check/control","--reqtype",
            "gz.msgs.WorldControl","--reptype","gz.msgs.Boolean","--timeout","3000",
            "--req",request],timeout=6)
        assert b"true" in reply
    rclpy.init(args=[])
    node = rclpy.create_node("op3_stack_probe")
    latest = {}
    for topic, msg in (("/robotis_op3/imu",Imu),("/robotis_op3/joint_states",JointState),
                       ("/joint_states", JointState)):
        node.create_subscription(msg, topic, lambda v,t=topic: latest.update({t:v}),
                                 qos_profile_sensor_data)
    pub = node.create_publisher(Float64MultiArray,"/robotis_op3_position/commands",1)
    def move(angle):
        target = [0.]*20
        target[12] = angle
        deadline = time.monotonic()+10
        while time.monotonic()<deadline:
            pub.publish(Float64MultiArray(data=target))
            for _ in range(30):
                rclpy.spin_once(node,timeout_sec=.003)
            if len(latest)!=3:
                continue
            q = [msg.position[msg.name.index("r_knee")] for msg in latest.values()
                 if isinstance(msg,JointState)]
            if all(abs(v-angle)<.003 for v in q):
                print(mode, "knee",angle,q,"IMU",latest["/robotis_op3/imu"].header.stamp,flush=True)
                return
        raise RuntimeError(f"target {angle} failed, streams {list(latest)}")
    try:
        start("ros2","run","robot_state_publisher","robot_state_publisher",str(robot))
        start("ros2","run","ros_gz_bridge","parameter_bridge","--ros-args","-p",
              f"config_file:={config/'bridge_parameters.yaml'}")
        start("gz","sim","-s","-r",str(world))
        for controller in ("joint_state_broadcaster","robotis_op3_position"):
            sp.run(["ros2","control","load_controller","--set-state","active",controller],
                   check=True,timeout=32)
        move(.06)
        control("pause: true")
        time.sleep(.2)
        control("pause: false")
        move(-.04)
        switch("deactivate")
        switch("activate")
        move(.025)
        if mode == "reference":
            control("reset {time_only: true}")
            time.sleep(4.)
            status = sp.check_output(["ros2", "control", "list_controllers"],timeout=12,text=True)
            print("after rewind",status,flush=True)
            if "robotis_op3_position" in status:
                assert "inactive" in status.split("robotis_op3_position",1)[1].splitlines()[0]
                switch("activate")
            else:
                # Sim 8 reconstructs the controller manager on time reset.
                for controller in ("joint_state_broadcaster","robotis_op3_position"):
                    sp.run(["ros2","control","load_controller","--set-state","active",controller],
                           check=True,timeout=25)
            latest.clear()
            move(-.055)
    finally:
        node.destroy_node()
        rclpy.shutdown()
        for child in reversed(children):
            if child.poll() is None:
                os.killpg(child.pid,signal.SIGINT)
        for child in children:
            try:
                child.wait(timeout=6)
            except sp.TimeoutExpired:
                os.killpg(child.pid,signal.SIGKILL)
                child.wait()


if __name__ == "__main__":
    assert sys.argv[1] in ("velocity","reference")
    os.environ.update(ROS_DOMAIN_ID="197",GZ_PARTITION=f"op3_stack_{os.getpid()}",
                      ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST",ROS_STATIC_PEERS="",
                      OP3_SIM_POSITION_GAIN="0.015")
    with tempfile.TemporaryDirectory() as tmp:
        run(Path(tmp),sys.argv[1])
