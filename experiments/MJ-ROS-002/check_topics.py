"""Check live joint, IMU, clock and TF delivery over an isolated ROS domain."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "MJ-ROS-001"))
from validate import stop, wait_for


NAMESPACE = "/mj_state"
TICK_NS = 20_000_000


def ns(stamp):
    return stamp.sec * 1_000_000_000 + stamp.nanosec


def check_cadence(stamps, rate):
    assert len(stamps) > rate, (len(stamps), rate)
    assert stamps == sorted(set(stamps))
    assert all(stamp % TICK_NS == 0 for stamp in stamps)
    cycles = [stamp // TICK_NS for stamp in stamps]
    due = [index for index in range(cycles[0], cycles[-1] + 1)
           if index == 0 or index * rate // 50 > (index - 1) * rate // 50]
    assert cycles == due, (rate, cycles, due)
    return {"messages": len(stamps), "simulated_hz": (len(stamps) - 1) * 1e9 / (stamps[-1] - stamps[0])}


def test_live(node, out, mapping, expected_parents, *, remap):
    import rclpy
    from geometry_msgs.msg import Twist
    from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy, qos_profile_sensor_data
    from rosgraph_msgs.msg import Clock
    from sensor_msgs.msg import Imu, JointState
    from tf2_msgs.msg import TFMessage

    label = "configured" if remap else "default"
    joint_topic = "joints" if remap else "robotis_op3/joint_states"
    imu_topic = "body_imu" if remap else "robotis_op3/imu"
    joint_rate, imu_rate = (30, 15) if remap else (50, 50)
    joints, imus, clocks, dynamic, static = [], [], [], [], []
    trace = out / f"{label}.jsonl"
    trace.unlink(missing_ok=True)
    command = [
        "ros2", "launch", "op3_mujoco_ros2", "velocity_adapter.launch.py",
        f"namespace:={NAMESPACE}", f"trace:={trace}",
        f"joint_state_topic:={joint_topic}", f"imu_topic:={imu_topic}",
        f"joint_state_hz:={joint_rate}", f"imu_hz:={imu_rate}",
    ]
    sensor_qos = 10 if remap else qos_profile_sensor_data
    subscriptions = (
        node.create_subscription(JointState, f"{NAMESPACE}/{joint_topic}", joints.append, sensor_qos),
        node.create_subscription(Imu, f"{NAMESPACE}/{imu_topic}", imus.append, sensor_qos),
        node.create_subscription(Clock, "/clock", clocks.append,
                                 QoSProfile(depth=10, reliability=ReliabilityPolicy.BEST_EFFORT)),
        node.create_subscription(TFMessage, "/tf", dynamic.append, 10),
        node.create_subscription(TFMessage, "/tf_static", static.append,
                                 QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL)),
    )
    publisher = node.create_publisher(Twist, f"{NAMESPACE}/cmd_vel", 1)
    log_path = out / f"{label}.log"
    with log_path.open("w") as log:
        process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        try:
            def ready():
                rclpy.spin_once(node, timeout_sec=0.02)
                return (all((clocks, joints, imus, dynamic, static))
                        and publisher.get_subscription_count() == 1)

            wait_for(ready, process, seconds=12)
            expected_nodes = {("robot_state_publisher", NAMESPACE), ("op3_mujoco", NAMESPACE)}
            assert expected_nodes <= set(node.get_node_names_and_namespaces())
            for topic in ("/tf", "/tf_static"):
                owners = node.get_publishers_info_by_topic(topic)
                assert len(owners) == 1
                assert (owners[0].node_name, owners[0].node_namespace) == ("robot_state_publisher", NAMESPACE)
            assert len(node.get_publishers_info_by_topic("/clock")) == 1

            started = time.monotonic()
            next_publish = started
            request = Twist()
            request.linear.x = 0.20
            while time.monotonic() - started < 3.0:
                now = time.monotonic()
                if now >= next_publish and now - started < 2.3:
                    publisher.publish(request)
                    next_publish = now + 0.05
                rclpy.spin_once(node, timeout_sec=0.005)
        finally:
            status = stop(process)
            for subscription in subscriptions:
                node.destroy_subscription(subscription)
            node.destroy_publisher(publisher)

    text = log_path.read_text()
    assert status in (0, 130) and text.count("process has finished cleanly") == 2, text
    rows = [json.loads(line) for line in trace.read_text().splitlines()]
    summary = rows.pop()["summary"]
    assert 0.95 <= summary["rtf"] <= 1.05 and not summary["fell"]
    assert summary["watchdog"] and any(row["source"] == "watchdog" for row in rows)
    assert any(row["command"][0] > 0.39 for row in rows)
    by_time = {round(row["time_s"] * 1e9): row for row in rows}

    clock_ns = [ns(msg.clock) for msg in clocks]
    joint_ns = [ns(msg.header.stamp) for msg in joints]
    imu_ns = [ns(msg.header.stamp) for msg in imus]
    counts = {
        "clock": check_cadence(clock_ns, 50),
        "joint_states": check_cadence(joint_ns, joint_rate),
        "imu": check_cadence(imu_ns, imu_rate),
    }
    common_start = max(clock_ns[0], joint_ns[0], imu_ns[0])
    common_end = min(clock_ns[-1], joint_ns[-1], imu_ns[-1])
    available_clock = set(clock_ns)
    joint_set = set(joint_ns)
    for timestamp in joint_ns + imu_ns:
        if common_start <= timestamp <= common_end:
            assert timestamp in available_clock
    if not remap:
        assert ({t for t in joint_ns if common_start <= t <= common_end}
                == {t for t in imu_ns if common_start <= t <= common_end})
    else:
        assert all(t in joint_set for t in imu_ns if common_start <= t <= common_end)

    position_index = [d["qpos"] - 7 for d in mapping.values()]
    velocity_index = [d["qvel"] - 6 for d in mapping.values()]
    measured = 0
    # Compare actual messages to same-time native trace data.
    for joint, timestamp in zip(joints, joint_ns):
        assert tuple(joint.name) == tuple(mapping) and not joint.effort
        assert len(joint.position) == len(joint.velocity) == 20
        if timestamp:
            row = by_time[timestamp]
            assert list(joint.position) == [row["joints"][i] for i in position_index]
            assert list(joint.velocity) == [row["joint_velocities"][i] for i in velocity_index]
            measured += 1
    assert measured > joint_rate
    for imu in imus:
        assert imu.header.frame_id == "body_link"
        q = imu.orientation
        assert abs(math.hypot(q.x, q.y, q.z, q.w) - 1.0) < 1e-12
        for vector in (imu.angular_velocity, imu.linear_acceleration):
            assert all(math.isfinite(value) for value in (vector.x, vector.y, vector.z))
        assert not any(imu.orientation_covariance)
        assert not any(imu.angular_velocity_covariance) and not any(imu.linear_acceleration_covariance)

    parents = {}
    tf_times = set()
    max_tf_angle_delta = 0.0
    by_joint_time = {stamp: dict(zip(msg.name, msg.position)) for stamp, msg in zip(joint_ns, joints)}
    child_joints = {child: joint for joint, (_parent, child) in expected_parents.items() if joint in mapping}
    tf_matches = 0
    for batch in static + dynamic:
        for frame in batch.transforms:
            child = frame.child_frame_id
            parent = frame.header.frame_id
            assert parents.setdefault(child, parent) == parent
            if child in child_joints:
                t = ns(frame.header.stamp)
                tf_times.add(t)
                if t in by_joint_time:
                    name = child_joints[child]
                    q = frame.transform.rotation
                    axis = mapping[name]["axis"]
                    magnitude = 2.0 * math.atan2(sum(a * b for a, b in zip(axis, (q.x, q.y, q.z))), q.w)
                    delta = math.remainder(magnitude - by_joint_time[t][name], 2.0 * math.pi)
                    max_tf_angle_delta = max(max_tf_angle_delta, abs(delta))
                    tf_matches += 1
    assert parents == {child: parent for parent, child in expected_parents.values()}
    assert {("base", "body_link"), ("head_tilt_link", "cam_link"), ("head_tilt_link", "cam_gazebo_link")} <= set(expected_parents.values())
    assert tf_matches >= 20 and max_tf_angle_delta < 1e-9
    assert all(t in joint_set for t in tf_times if common_start <= t <= common_end)
    return {"rates": counts, "tf_edges": len(parents), "tf_max_joint_angle_difference_rad": max_tf_angle_delta,
            "tf_joint_matches": tf_matches, "rtf": summary["rtf"], "watchdog": summary["watchdog"],
            "startup_clock_seen": 0 in clock_ns}


def test_disabled(node, out):
    import rclpy
    from rclpy.qos import qos_profile_sensor_data
    from sensor_msgs.msg import JointState

    with (out / "disabled.log").open("w") as log:
        process = subprocess.Popen(
            ["ros2", "launch", "op3_mujoco_ros2", "velocity_adapter.launch.py",
             "namespace:=/mj_disabled", "publish_clock:=false", "robot_state_publisher:=false"],
            stdout=log, stderr=subprocess.STDOUT, start_new_session=True,
        )
        messages = []
        subscriber = node.create_subscription(
            JointState, "/mj_disabled/robotis_op3/joint_states", messages.append, qos_profile_sensor_data)
        try:
            def ready():
                rclpy.spin_once(node, timeout_sec=0.02)
                return bool(messages)

            wait_for(ready, process, seconds=10)
            assert not node.get_publishers_info_by_topic("/clock")
            assert not node.get_publishers_info_by_topic("/tf") and not node.get_publishers_info_by_topic("/tf_static")
            assert len(messages[0].position) == 20
        finally:
            status = stop(process)
            node.destroy_subscription(subscriber)
    assert status in (0, 130)
    assert "process has finished cleanly" in (out / "disabled.log").read_text()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    os.environ.pop("ROS_LOCALHOST_ONLY", None)
    os.environ.update(ROS_DOMAIN_ID="174", ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST", ROS_STATIC_PEERS="")

    import rclpy
    from rclpy.node import Node

    mapping = json.loads((args.output / "model.json").read_text())["mapping"]
    joints = ElementTree.parse(args.output / "op3.urdf").getroot().findall("joint")
    expected_parents = {j.get("name"): (j.find("parent").get("link"), j.find("child").get("link")) for j in joints}
    rclpy.init()
    node = Node("mj_ros_002_validation")
    try:
        results = {
            "default": test_live(node, args.output, mapping, expected_parents, remap=False),
            "configured": test_live(node, args.output, mapping, expected_parents, remap=True),
        }
        test_disabled(node, args.output)
        results["clock_tf_disabled"] = True
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
    rendered = json.dumps(results, indent=2)
    (args.output / "topics.json").write_text(rendered + "\n")
    print(rendered)


if __name__ == "__main__":
    main()
