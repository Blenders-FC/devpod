"""Run the MJ-ROS-001 DevPod campaign from the workspace root under system Python."""
import argparse
import json
import math
import os
from pathlib import Path
import pty
import signal
import subprocess
import sys
import time


ROOT = Path("src/ROBOTIS-OP3-Simulations/.native-runtime").resolve()
PAYLOAD = ROOT / "op3_mujoco_runtime"
VENV = ROOT / "venv/bin/python"
TRIALS = {"forward": [0.4, 0, 0], "turn": [0.25, 0, 0.25], "zero": [0, 0, 0]}
NODE = "op3_mujoco"
NAMESPACE = "/mj_adapter"
TOPIC = NAMESPACE + "/velocity"


def standalone(timeline_path, output):
    sys.path.insert(0, str(PAYLOAD))
    from benchmark import Walker

    timeline = json.loads(timeline_path.read_text())
    command = timeline["commands"][0]["command"]
    walker = Walker(PAYLOAD / "models/playground/locomotion/op3/xmls",
                    PAYLOAD / "models/mujoco_menagerie", PAYLOAD / "policies/baseline/policy.npz",
                    command)
    with output.open("w") as trace:
        for cycle in range(1, timeline["cycles"] + 1):
            _, _, fell = walker.walk()
            row = {
                "cycle": cycle, "physics_steps": cycle * walker.substeps, "time_s": walker.data.time,
                "action": walker.previous_action.tolist(), "joints": walker.data.qpos[7:].tolist(),
                "base": walker.data.qpos[:3].tolist(), "torso_quat": walker.data.xquat[walker.torso].tolist(),
                "fell": fell,
            }
            print(json.dumps(row, allow_nan=False), file=trace)
            if fell:
                break


def launch_command(trace, *args):
    return ["ros2", "launch", "op3_mujoco_ros2", "velocity_adapter.launch.py",
            f"runtime_root:={ROOT}", f"namespace:={NAMESPACE}", "cmd_vel_topic:=velocity",
            f"trace:={trace}", *args]


def read_trace(path):
    with path.open() as file:
        lines = [json.loads(line) for line in file]
    return lines[:-1], lines[-1]["summary"]


def regression(out, env):
    results = {}
    for trial, command in TRIALS.items():
        timeline = out / f"{trial}-timeline.json"
        timeline.write_text(json.dumps({"cycles": 500, "commands": [{"cycle": 0, "command": command}]}))
        reference = out / f"{trial}-native.jsonl"
        trace = out / f"{trial}-adapter.jsonl"
        trace.unlink(missing_ok=True)
        subprocess.run([VENV, __file__, "--standalone", timeline, reference], env=env, check=True, timeout=15)
        with (out / f"{trial}-adapter.log").open("w") as log:
            subprocess.run(launch_command(trace, "realtime:=false", f"timeline:={timeline}"),
                           stdout=log, stderr=subprocess.STDOUT, env=env, check=True, timeout=20)
        rows, summary = read_trace(trace)
        baseline = [json.loads(line) for line in reference.read_text().splitlines()]
        assert len(rows) == len(baseline) == 500, summary
        vector_fields = ("action", "joints", "base", "torso_quat")
        maximum = {name: 0.0 for name in vector_fields}
        for actual, expected in zip(rows, baseline):
            assert actual["source"] == "script"
            assert all(abs(a - b) < 1e-7 for a, b in zip(actual["command"], command))
            for key in ("cycle", "physics_steps", "time_s", "fell"):
                assert actual[key] == expected[key], (trial, key, actual["cycle"])
            for name in vector_fields:
                maximum[name] = max(maximum[name], *(abs(a - b) for a, b in zip(actual[name], expected[name])))
        assert all(value == 0 for value in maximum.values()), maximum
        assert summary["physics_steps"] == 2500 and summary["policy_steps"] == 500 and not summary["fell"]
        assert math.isclose(summary["time_s"], 10.0, abs_tol=1e-12)
        assert summary["physics_dt_s"] == 0.004 and summary["policy_dt_s"] == 0.02
        assert summary["rtf"] >= 1.0
        results[trial] = {"summary": summary, "max_abs_discrepancy": maximum,
                          "final_base_m": rows[-1]["base"]}
    return results


def wait_for(predicate, process, seconds=8):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        if process.poll() is not None:
            raise RuntimeError(f"Process exited before the readiness check: {process.args}")
        if predicate():
            return
        time.sleep(0.02)
    raise TimeoutError(f"Readiness timed out: {process.args}")


def stop(process, group=False):
    if process.poll() is None:
        if group:
            os.killpg(process.pid, signal.SIGINT)
        else:
            process.send_signal(signal.SIGINT)
        try:
            return process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=3)
            raise
    return process.returncode


def live(out, env, node, case, yaw_gain=1.5):
    from geometry_msgs.msg import Twist

    yaw_only = case == "yaw-keyboard"
    label = f"{case}-{yaw_gain}" if yaw_only else case
    trace = out / f"{label}.jsonl"
    trace.unlink(missing_ok=True)
    log_path = out / f"{label}.log"
    with log_path.open("w") as log:
        process = subprocess.Popen(launch_command(trace, f"yaw_gain:={yaw_gain}",
                                                   f"gui:={'true' if case == 'viewer' else 'false'}"),
                                   stdout=log, stderr=subprocess.STDOUT, env=env, start_new_session=True)
        publisher = None
        try:
            def ready():
                return ((NODE, NAMESPACE) in node.get_node_names_and_namespaces()
                        and any(endpoint.node_name == NODE
                                and endpoint.node_namespace == NAMESPACE
                                and endpoint.topic_type == "geometry_msgs/msg/Twist"
                                for endpoint in node.get_subscriptions_info_by_topic(TOPIC))
                        and "Ready on" in log_path.read_text())

            wait_for(ready, process)
            time.sleep(0.08)  # Record startup at zero before creating a publisher.
            if case == "interactive":
                with (out / "graph.log").open("w") as graph:
                    subprocess.run(["ros2", "node", "info", f"{NAMESPACE}/{NODE}", "--no-daemon", "--spin-time", "6"],
                                   env=env, stdout=graph, stderr=subprocess.STDOUT, check=True, timeout=16)
            if case == "keyboard" or yaw_only:
                master, slave = pty.openpty()
                keyboard_log_path = out / f"{label}-input.log"
                with keyboard_log_path.open("w") as keyboard_log:
                    keyboard = subprocess.Popen(
                        ["ros2", "run", "rl_walking_policy", "op3_keyboard", "--ros-args",
                         "-r", f"cmd_vel:={TOPIC}"],
                        stdin=slave, stdout=keyboard_log, stderr=subprocess.STDOUT,
                        env=env, start_new_session=True,
                    )
                    os.close(slave)
                    try:
                        wait_for(lambda: any(endpoint.node_name == "op3_keyboard"
                                             for endpoint in node.get_publishers_info_by_topic(TOPIC)), keyboard)
                        wait_for(lambda: "Hold key" in keyboard_log_path.read_text(), keyboard)
                        if yaw_only:
                            time.sleep(1.5)
                            for key in (b"a", b"d"):
                                os.write(master, key)
                                time.sleep(1.7)  # 0.7 s key lease, then settle at zero.
                        else:
                            time.sleep(0.12)
                            for key in (b"w", b"q", b"a"):
                                os.write(master, key)
                                time.sleep(0.16)
                                os.write(master, b" ")
                                time.sleep(0.20)
                    finally:
                        stop(keyboard, group=True)
                        os.close(master)
            else:
                publisher = node.create_publisher(Twist, TOPIC, 1)
                wait_for(lambda: publisher.get_subscription_count() == 1, process)

                def send(command, count=1):
                    message = Twist()
                    message.linear.x, message.linear.y, message.angular.z = command
                    for _ in range(count):
                        publisher.publish(message)
                        time.sleep(0.05)

                if case == "interactive":
                    send((0.6, 0.0, 0.0), 5)  # Verify forward clipping.
                    time.sleep(0.42)  # Allow the lease to expire at a boundary.
                    send((0.0, 0.15, 0.0), 3)
                    send((0.0, 0.0, 0.0), 4)
                    send((0.0, 0.0, 0.40), 3)
                    send((float("nan"), 0.0, 0.0))
                    time.sleep(0.10)
                    send((0.0, 0.15, 0.40))  # Combined commands are invalid on the live interface.
                    time.sleep(0.10)
                    send((0.14, 0.0, 0.0))  # Below the existing forward threshold.
                    time.sleep(0.10)
                    send((0.0, 0.0, 0.0), 6)
                else:
                    send((0.20, 0.0, 0.0), 4)
                    send((0.0, 0.0, 0.0), 6)
        finally:
            status = stop(process)
            if publisher is not None:
                node.destroy_publisher(publisher)
    rows, summary = read_trace(trace)
    recorded = log_path.read_text()
    assert status in (0, 130) and "process has finished cleanly" in recorded, recorded
    assert f"using {VENV}, Python 3.12.3, MuJoCo 4.2.0, NumPy 2.6.0" in recorded
    assert summary["reason"] == "shutdown" and not summary["fell"], summary
    assert summary["mode"] == "interactive" and 0.95 <= summary["rtf"] <= 1.05, summary
    assert any(row["source"] == "idle" and row["command"] == [0, 0, 0] for row in rows)

    def reached(expected):
        return any(row["source"] == "ros" and all(abs(a - b) < 1e-7
                   for a, b in zip(row["requested_command"], expected)) for row in rows)

    assert reached((0.0, 0.0, 0.0))
    if yaw_only:
        measurements = {}
        for sign, direction in ((1, "ccw"), (-1, "cw")):
            selected = [i for i, row in enumerate(rows)
                        if row["source"] == "ros" and row["requested_command"][2] == sign * 0.40]
            assert 30 <= len(selected) <= 40, (direction, len(selected))
            first = rows[selected[0]]
            assert math.isclose(first["command"][2], sign * 0.40 * yaw_gain, abs_tol=1e-7)
            before = torso_yaw(rows[selected[0] - 1])
            after = torso_yaw(rows[selected[-1]])
            turn = math.degrees(math.atan2(math.sin(after - before), math.cos(after - before)))
            assert sign * turn > (5.0 if yaw_gain == 1.0 else 15.0), (direction, turn)
            measurements[direction] = {"degrees": turn, "active_sim_s": len(selected) * 0.02,
                                       "policy_yaw_rad_s": first["command"][2]}
        return {"turns": measurements, "summary": summary}

    assert reached((0.20, 0.0, 0.0))
    assert any(row["source"] == "ros" and abs(row["command"][0] - 0.40) < 1e-7
               for row in rows)
    if case in ("interactive", "keyboard"):
        assert reached((0.0, 0.15, 0.0)) and reached((0.0, 0.0, 0.40))
        assert any(row["source"] == "ros" and math.isclose(row["command"][2], 0.60, abs_tol=1e-7)
                   for row in rows)
    if case == "interactive":
        watchdogs = [row for row in rows if row["source"] == "watchdog"]
        assert len(watchdogs) == 1 and watchdogs[0]["command"] == [0, 0, 0]
        assert 0.35 <= watchdogs[0]["watchdog_s"] < 0.40, watchdogs
        assert summary["rejected"] == 3
        assert sum(row["source"] == "rejected" and row["command"] == [0, 0, 0] for row in rows) == 3
        summary["watchdog_overrun_ms"] = 1000 * (watchdogs[0]["watchdog_s"] - 0.35)
        summary["consumed_receipts"] = sum(row["receipt_s"] is not None for row in rows)
    if case == "viewer":
        assert "viewer=True" in recorded
    return summary


def torso_yaw(row):
    w, x, y, z = row["torso_quat"]
    return math.atan2(2.0 * (w * z + x * y), 1.0 - 2.0 * (y * y + z * z))


def translation_trials(out, env, node):
    from geometry_msgs.msg import Twist

    trials = {
        "forward": (0, 0.20),
        "backward": (0, -0.20),
        "left": (1, 0.15),
        "right": (1, -0.15),
    }
    results = {}
    for profile in ("direct", "walk"):
        results[profile] = {}
        for name, (axis, request) in trials.items():
            trace = out / f"{profile}-{name}.jsonl"
            trace.unlink(missing_ok=True)
            log_path = trace.with_suffix(".log")
            with log_path.open("w") as log:
                process = subprocess.Popen(
                    launch_command(trace, f"translation_profile:={profile}"), stdout=log,
                    stderr=subprocess.STDOUT, env=env, start_new_session=True,
                )
                publisher = node.create_publisher(Twist, TOPIC, 1)
                try:
                    wait_for(lambda: publisher.get_subscription_count() == 1
                             and "Ready on" in log_path.read_text(), process)
                    time.sleep(1.5)
                    command = Twist()
                    if axis == 0:
                        command.linear.x = request
                    else:
                        command.linear.y = request
                    for _ in range(60):
                        publisher.publish(command)
                        time.sleep(0.05)
                    for _ in range(30):
                        publisher.publish(Twist())
                        time.sleep(0.05)
                finally:
                    node.destroy_publisher(publisher)
                    status = stop(process)
            rows, summary = read_trace(trace)
            assert status in (0, 130) and summary["reason"] == "shutdown" and not summary["fell"], summary
            active = [index for index, row in enumerate(rows)
                      if row["source"] == "ros" and row["requested_command"][axis] == request]
            assert active and active[-1] - active[0] >= 140
            start = rows[active[0] - 1]["base"][axis]
            delta = rows[active[-1]]["base"][axis] - start
            assert rows[-1]["command"] == [0, 0, 0]
            if profile == "direct":
                assert abs(delta) < 0.04, (name, delta)
            else:
                assert math.copysign(1.0, request) * delta > 0.40, (name, delta)
            results[profile][name] = {
                "requested_mps": request, "applied_mps": rows[active[0]]["command"][axis],
                "displacement_m": delta, "active_sim_s": len(active) * 0.020, "fell": summary["fell"],
            }
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--standalone", nargs=2, type=Path)
    parser.add_argument("--output", type=Path, default=Path("build/mj-ros-001-validation"))
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--translation", action="store_true", help="Measure sustained translation")
    modes.add_argument("--yaw", action="store_true", help="Measure isolated keyboard yaw taps")
    args = parser.parse_args()
    if args.standalone:
        standalone(*args.standalone)
        return

    # Apply discovery isolation before starting any ROS context or subprocess.
    os.environ.pop("ROS_LOCALHOST_ONLY", None)
    os.environ.update(ROS_DOMAIN_ID="173", ROS_AUTOMATIC_DISCOVERY_RANGE="LOCALHOST",
                      ROS_STATIC_PEERS="", OPENBLAS_NUM_THREADS="1", MUJOCO_GL="disable",
                      LIBGL_ALWAYS_SOFTWARE="1", PYTHONDONTWRITEBYTECODE="1")
    env = os.environ.copy()
    args.output.mkdir(parents=True, exist_ok=True)
    results = {} if args.translation or args.yaw else {"regression": regression(args.output, env)}

    import rclpy
    from rclpy.node import Node

    rclpy.init()
    node = Node("mj_ros_001_validation")
    try:
        if args.translation:
            results["translation"] = translation_trials(args.output, env, node)
        elif args.yaw:
            results["yaw"] = {str(gain): live(args.output, env, node, "yaw-keyboard", yaw_gain=gain)
                              for gain in (1.0, 1.5)}
        else:
            for case in ("interactive", "keyboard", "viewer"):
                results[case] = live(args.output, env, node, case)
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
    rendered = json.dumps(results, indent=2)
    filename = "summary.json"
    if args.translation:
        filename = "translation-summary.json"
    elif args.yaw:
        filename = "yaw-summary.json"
    (args.output / filename).write_text(rendered + "\n")
    print(rendered)


if __name__ == "__main__":
    main()
