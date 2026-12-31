"""Smoke-test Jazzy message serialization and the workspace's image conversion."""
import argparse
import sys
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("probe", choices=("messages", "cv-bridge"))
args = parser.parse_args()

# Keep the runtime's pinned NumPy ahead of Ubuntu packages such as PyYAML.
# This process alone sees APT Python packages. The benchmark venv stays isolated.
if sys.prefix != sys.base_prefix:
    sys.path.append(str(Path(sys.base_prefix) / "lib/python3/dist-packages"))

import numpy as np
from rclpy.serialization import deserialize_message, serialize_message
from sensor_msgs.msg import Image


def round_trip(message):
    payload = serialize_message(message)
    restored = deserialize_message(payload, type(message))
    assert restored == message
    print(f"{type(message).__name__}: {len(payload)} serialized bytes")


print(f"Python {sys.version.split()[0]}, NumPy {np.__version__} ({np.__file__})", flush=True)
if args.probe == "messages":
    import mujoco
    import rclpy
    from geometry_msgs.msg import Twist
    from rosgraph_msgs.msg import Clock
    from sensor_msgs.msg import Imu, JointState

    print(f"MuJoCo {mujoco.__version__}, rclpy {rclpy.__file__}")
    twist = Twist()
    twist.linear.x = float(np.float32(0.4))
    twist.angular.z = 0.25
    imu = Imu()
    imu.orientation.w = 1.0
    imu.angular_velocity.z = 0.25
    joints = JointState(name=["r_knee"], position=np.array([0.125], dtype=np.float64))
    clock = Clock()
    clock.clock.sec = 10
    clock.clock.nanosec = 20_000_000
    pixels = np.arange(18, dtype=np.uint8).reshape(2, 3, 3)
    rgb = Image(height=2, width=3, encoding="rgb8", step=9, data=pixels.tobytes())
    for message in (twist, imu, joints, clock, rgb):
        round_trip(message)
else:
    import cv2
    from cv_bridge import CvBridge
    from cv_bridge.boost.cv_bridge_boost import getCvType

    print(f"OpenCV {cv2.__version__}")
    pixels = np.arange(18, dtype=np.uint8).reshape(2, 3, 3)
    assert getCvType("rgb8") == cv2.CV_8UC3
    bridge = CvBridge()
    message = bridge.cv2_to_imgmsg(pixels, encoding="rgb8")
    round_trip(message)
    np.testing.assert_array_equal(bridge.imgmsg_to_cv2(message, "bgr8"), pixels[:, :, ::-1])
    print("CvBridge RGB-to-BGR conversion passed")
