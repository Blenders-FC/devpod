# MJ-ENV-001B — Native MuJoCo DevPod migration

Objective as of 2026-12-30 UTC. Install the frozen MJ-PERF-001 CPU runtime, validate matched walking and ROS Jazzy interoperability, and measure software graphics independently. The active shell is in Docker with Ubuntu 24.04.5, ROS Jazzy and Gazebo Sim 8.16.0. The transferred archive SHA-256 matches MJ-PACK-001. The runtime will live beside the OP3 simulation packages in a hidden local directory.

## Completed

The [migration report](../../experiments/MJ-ENV-001/MJ-ENV-001.md) records the verified install, commands, versions, host comparison and known limitations. The installed payload, venv and optional local OSMesa files are in `src/ROBOTIS-OP3-Simulations/.native-runtime/`. This location is local to the simulation checkout and outside the package build. The transferred archive remains the provisioning input.

- Audited archive paths and file types, checked the archive SHA-256 against MJ-PACK-001 and verified all 89 manifest entries with `sha256sum -c`. Direct `MjModel.from_xml_path` resolved 48 meshes and 20 actuators.
- Installed offline with system Python 3.12.3 and `pip --python` after `venv --without-pip`. The initial `ensurepip` attempt failed because the container lacks it. The system-site-packages trial exposed a SciPy constraint conflict, so the final venv is isolated. With the ROS path omitted, `pip check` passed. Repeated a clean install in a temporary directory and ran the 100-cycle smoke at 162.48× with 0.756828 m forward travel and no fall. The first fresh-run attempt to source ROS under Bash nounset failed on `AMENT_TRACE_SETUP_FILES`. Sourcing under ordinary Bash succeeded, and the fresh ROS message probe passed.
- Ran the unchanged `benchmark.py` in separate unpaced processes. All forward, turn and zero-command trials completed 500 cycles without a fall. Forward and turn motion JSON matched the native host comparison exactly. Headless physics reached 248.78×, and physics plus NumPy reached 162.86× in the matched forward benchmark.
- Downloaded and extracted the pinned OSMesa deb locally and installed the pinned graphics wheels in the venv. X11 and OSMesa context probes reported llvmpipe. RGB reached 1.81× at 12.5 Hz and 0.88× at 25 Hz. The passive viewer completed 500 syncs at 100.62× and exited cleanly.
- Ran [check_ros.py](../../experiments/MJ-ENV-001/check_ros.py). Five message types serialized and deserialized in the native venv with ROS Jazzy. CvBridge's OpenCV dependency failed to import against NumPy 2.6.0. The same bridge probe passed image conversion and serialization under system NumPy 1.26.4.
- Updated this record, `CURRENT_TASK.md`, `PROGRESS.md` and `NEXT_STEPS.md`. Added the migration report, compatibility probe and raw DevPod evidence under `experiments/MJ-ENV-001/`.

Open limitations are software 25 Hz RGB below real time, in-process OpenCV incompatibility with NumPy 2, and the absence of a host zero-command policy trial for comparison. Results cover one OP3 on the exported floor scene. MJ-ENV-001B stops here. Gazebo fidelity remains paused, and MJ-ROS-001 has not started.

Last updated 2026-12-30 UTC.
