"""Validate paced soccer resets and compare both ROS scene trajectories."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "MJ-ROS-001"))
from validate import TRIALS, read_trace, regression, stop, wait_for


NS = "/mj_soccer"
PREFIX = NS + "/op3_mujoco"


def ns(stamp):
    return stamp.sec * 1_000_000_000 + stamp.nanosec


def command(*args):
    return ["ros2", "launch", "op3_mujoco_ros2", "velocity_adapter.launch.py",
            f"namespace:={NS}", "scene:=soccer", *args]


def compare_scenes(out, env):
    reference = out / "reference"
    reference.mkdir(exist_ok=True)
    # Existing harness verifies ROS reference output against the standalone bundle first.
    reference_results = regression(reference, env)
    results = {}
    for trial in TRIALS:
        trace = out / f"{trial}-soccer.jsonl"
        trace.unlink(missing_ok=True)
        fixture = reference / f"{trial}-timeline.json"
        with (out / f"{trial}-soccer.log").open("w") as log:
            subprocess.run(command("realtime:=false", "ball_position:=[2.8,2.3,null]",
                                   f"timeline:={fixture}", f"trace:={trace}"),
                           stdout=log, stderr=subprocess.STDOUT, check=True, timeout=20, env=env)
        actual, summary = read_trace(trace)
        expected, baseline = read_trace(reference / f"{trial}-adapter.jsonl")
        assert len(actual) == len(expected) == 500
        maxima = dict.fromkeys(("action", "joints", "base", "torso_quat"), 0.0)
        for a, b in zip(actual, expected):
            assert all(a[key] == b[key] for key in ("cycle", "physics_steps", "time_s", "fell", "command"))
            assert set(a["soccer"]["ball_contacts"]) <= {"floor"}
            for key in maxima:
                maxima[key] = max(maxima[key], *(abs(x - y) for x, y in zip(a[key], b[key])))
        assert all(maxima[k] < limit for k, limit in
                   (("action", 2e-4), ("joints", 1e-4), ("base", 1e-5), ("torso_quat", 1e-5)))
        assert not summary["fell"] and summary["physics_steps"] == 2500 and summary["rtf"] > 5
        results[trial] = {"soccer": summary, "reference": baseline, "max_abs": maxima,
                          "final_base_m": actual[-1]["base"]}
    fixture = reference / "forward-timeline.json"
    log_path = out / "untraced.log"
    with log_path.open("w") as log:
        subprocess.run(command("realtime:=false", "ball_position:=[2.8,2.3,null]", f"timeline:={fixture}"),
                       stdout=log, stderr=subprocess.STDOUT, check=True, timeout=20, env=env)
    summary = next(json.loads(line[line.index('{"reason"'):]) for line in log_path.read_text().splitlines()
                   if '{"reason"' in line)
    assert summary["policy_steps"] == 500 and not summary["fell"] and summary["rtf"] > 5
    return {"reference_against_standalone": reference_results, "soccer_against_reference": results,
            "untraced_forward": summary}


def check_live(out):
    import rclpy
    from diagnostic_msgs.msg import DiagnosticArray
    from geometry_msgs.msg import Twist
    from op3_gazebo_utils_interfaces.srv import SetPose, SetScene
    from rclpy.node import Node
    from rclpy.qos import DurabilityPolicy, QoSProfile, qos_profile_sensor_data
    from rosgraph_msgs.msg import Clock
    from sensor_msgs.msg import Imu, JointState
    from std_srvs.srv import Trigger
    from tf2_msgs.msg import TFMessage

    trace = out / "live.jsonl"
    trace.unlink(missing_ok=True)
    log_path = out / "live.log"
    metrics = {}
    clocks, joints, imus, tf, static_tf, debug = [], [], [], [], [], []
    rclpy.init()
    node = Node("mj_ros_003_validation")
    publisher = node.create_publisher(Twist, NS + "/cmd_vel", 1)
    node.create_subscription(Clock, "/clock", clocks.append, qos_profile_sensor_data)
    node.create_subscription(JointState, NS + "/robotis_op3/joint_states", joints.append, 10)
    node.create_subscription(Imu, NS + "/robotis_op3/imu", imus.append, 10)
    node.create_subscription(TFMessage, "/tf", tf.append, 10)
    node.create_subscription(TFMessage, "/tf_static", static_tf.append,
                             QoSProfile(depth=10, durability=DurabilityPolicy.TRANSIENT_LOCAL))

    def record(message):
        entry = {field.key: json.loads(field.value) for field in message.status[0].values}
        entry["stamp_ns"] = ns(message.header.stamp)
        assert message.header.frame_id == "mujoco_world"
        debug.append(entry)

    node.create_subscription(DiagnosticArray, PREFIX + "/soccer_state", record, 20)
    types = dict(reset_robot=Trigger, reset_ball=Trigger, reset_all=Trigger,
                 set_robot_pose=SetPose, set_ball_pose=SetPose, set_scene=SetScene)
    clients = {name: node.create_client(kind, PREFIX + "/" + name) for name, kind in types.items()}

    try:
        with log_path.open("w") as log:
            process = subprocess.Popen(command("debug_ground_truth:=true", f"trace:={trace}"),
                                       stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
            try:
                def ready():
                    rclpy.spin_once(node, timeout_sec=0.02)
                    return (all((clocks, joints, imus, tf, static_tf, debug))
                            and all(client.service_is_ready() for client in clients.values())
                            and publisher.get_subscription_count() == 1)

                wait_for(ready, process, seconds=12)

                def wait(duration, velocity=None):
                    until = time.monotonic() + duration
                    next_message = 0.0
                    while time.monotonic() < until:
                        now = time.monotonic()
                        if velocity and now >= next_message:
                            msg = Twist()
                            msg.linear.x = velocity
                            publisher.publish(msg)
                            next_message = now + 0.05
                        rclpy.spin_once(node, timeout_sec=0.005)

                def reset(name, request=None, *, success=True):
                    offset = len(debug)
                    future = clients[name].call_async(request or types[name].Request())
                    rclpy.spin_until_future_complete(node, future, timeout_sec=3.0)
                    assert future.done(), (name, "service callback timed out")
                    reply = future.result()
                    assert reply.success == success, (name, reply.message)
                    if not success:
                        wait(0.08)
                        assert all(event["event"] == "sample" for event in debug[offset:])
                        return reply.message
                    until = time.monotonic() + 1.5
                    while not any(event["event"] == name for event in debug[offset:]):
                        assert time.monotonic() < until, (name, "reset commit sample missing")
                        rclpy.spin_once(node, timeout_sec=0.02)
                    event = next(event for event in debug[offset:] if event["event"] == name)
                    assert reply.message == f"{name} committed at simulation time {event['stamp_ns']/1e9:.6f} s"
                    return event

                wait(0.9, 0.20)
                assert debug[-1]["robot_position"][0] > 0.10
                default = reset("reset_robot")
                assert default["robot_position"][:2] == [0, 0] and default["episode_time_s"] == 0
                wait(0.12)
                custom = reset("set_robot_pose", SetPose.Request(x=0.35, y=-0.4, z=0.0, yaw=0.7))
                assert custom["robot_position"][:2] == [0.35, -0.4]
                assert math.isclose(custom["robot_orientation_xyzw"][2], math.sin(0.35), abs_tol=1e-12)
                for x, y in ((1.2, 0.35), (-1.3, 0.85)):
                    ball = reset("set_ball_pose", SetPose.Request(x=x, y=y, z=0.13, yaw=-0.5))
                    assert ball["ball_position"] == [x, y, 0.13]
                    assert ball["ball_linear_velocity"] == ball["ball_angular_velocity"] == [0, 0, 0]
                default_ball = reset("reset_ball")
                assert default_ball["ball_position"][:2] == [0.5, 0.0]

                failures = [
                    reset("set_ball_pose", SetPose.Request(x=0.35, y=-0.4, z=0.29), success=False),
                    reset("set_ball_pose", SetPose.Request(x=1.0, y=0.0, z=0.07), success=False),
                    reset("set_robot_pose", SetPose.Request(x=float("nan"), y=0.0, z=0.0), success=False),
                    reset("set_scene", SetScene.Request(robot_x=-1.1, robot_y=-0.8, ball_x=10.0, ball_z=0.12), success=False),
                ]
                assert "overlaps" in failures[0] and "radius" in failures[1] and "finite" in failures[2] and "outside" in failures[3]
                assert abs(debug[-1]["robot_position"][0] - 0.35) < 0.08
                combined = reset("set_scene", SetScene.Request(robot_x=-0.8, robot_y=-0.5, robot_yaw=0.2,
                                                               ball_x=1.0, ball_y=0.8, ball_z=0.12))
                assert combined["robot_position"][:2] == [-0.8, -0.5] and combined["ball_position"] == [1, 0.8, 0.12]
                complete = reset("reset_all")
                assert complete["robot_position"][:2] == [0, 0] and complete["ball_position"][:2] == [0.5, 0.0]
                wait(0.7, 0.20)
                wait(0.5)
                metrics = {"first_robot_reset": default, "custom_robot_reset": custom, "reset_all": complete,
                           "invalid_requests": failures}
            finally:
                status = stop(process)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()

    assert status in (0, 130) and log_path.read_text().count("process has finished cleanly") == 2
    rows, summary = read_trace(trace)
    after_reset = [row for row in rows if metrics["first_robot_reset"]["stamp_ns"] < round(1e9 * row["time_s"])
                   < metrics["custom_robot_reset"]["stamp_ns"]]
    assert after_reset and all(row["command"] == [0, 0, 0] for row in after_reset)
    assert not summary["fell"] and 0.95 < summary["rtf"] < 1.05 and summary["watchdog"]
    stamps = {
        "clock": [ns(msg.clock) for msg in clocks], "joint": [ns(msg.header.stamp) for msg in joints],
        "imu": [ns(msg.header.stamp) for msg in imus],
    }
    for series in stamps.values():
        assert series == sorted(set(series)) and series[-1] > metrics["reset_all"]["stamp_ns"]
    assert len(set(stamps["joint"]) & set(stamps["imu"]) & set(stamps["clock"])) >= 50
    frames = {transform.child_frame_id for msg in tf + static_tf for transform in msg.transforms}
    assert len(frames) == 23 and all(frame in frames for frame in ("body_link", "cam_link"))
    assert max(ns(t.header.stamp) for msg in tf for t in msg.transforms) > metrics["reset_all"]["stamp_ns"]
    metrics.update(summary=summary, tf_edges=len(frames), received={k: len(v) for k, v in stamps.items()})
    return metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    os.environ.pop("ROS_LOCALHOST_ONLY", None)
    os.environ.update(ROS_DOMAIN_ID="175", ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST", ROS_STATIC_PEERS="",
                      MUJOCO_GL="disable", OPENBLAS_NUM_THREADS="1", PYTHONDONTWRITEBYTECODE="1")
    results = {"regression": compare_scenes(args.output, os.environ.copy()), "live": check_live(args.output)}
    (args.output / "ros.json").write_text(json.dumps(results, indent=2) + "\n")
    print(json.dumps(results["live"], indent=2))


if __name__ == "__main__":
    main()
