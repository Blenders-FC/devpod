# MJ-PACK-001 — Portable native MuJoCo runtime archive

Completed 2026-12-30 on the Ubuntu 24.04 x86-64 host. Packaged the validated MJ-PERF-001 CPU baseline for later migration. The reference files and DevPod were untouched.

[op3_mujoco_runtime.tar.gz](../../experiments/MJ-PERF-001/op3_mujoco_runtime.tar.gz) is 37,788,570 bytes. SHA-256 `bf79cb83a41221fb37a3863405e04d82a403d7ee77139c6dd277ac2b07f65cf3`. The archive contains unchanged native and reference benchmark scripts, the standalone NumPy actor, two MJCFs, 48 STL files, and the unchanged baseline checkpoint. It includes offline CPython 3.12 Linux x86-64 wheels for MuJoCo Core 4.2.0 and NumPy 2.6.0, license texts and notices, a relative-path README, the benchmark report with a portable reproduction section, and the original result JSONs. License provenance is recorded in the archive. The author identifies the checkpoint as Apache-2.0 on the [model card](https://huggingface.co/YauhenBichel/op3-humanoid-walking-ppo).

- Extracted with `tar -xzf` into a new temporary directory. `sha256sum --quiet -c SHA256SUMS` verified all 89 entries, and the path audit found no personal absolute paths in exported runtime text or symlinks in the archive. `MjModel.from_xml_path` directly resolved the scene include and all 48 meshes.
- Created a fresh Python 3.12.3 venv outside the extraction subtree, installed from the bundled wheelhouse with `pip install --no-index --find-links wheels -r requirements.txt`, and ran `pip check` successfully. Verified both installed pins and absence of JAX, MJX, Brax, Warp, rclpy, GLFW and PyOpenGL from the import path.
- Ran the README's `benchmark.py --mode policy --cycles 100 --command 0.4 0 0` command with the three relative asset arguments. Completed 2.0 simulated seconds without termination, advancing 0.756828 m at 158.82× real time.
- Published the verified archive under `experiments/MJ-PERF-001/` and confirmed it was byte-identical to the tested archive with `cmp`. Updated this record and `CURRENT_TASK.md`, `PROGRESS.md` and `NEXT_STEPS.md`.

DevPod runtime validation remains future work. Wheelhouse verification covers CPython 3.12 on x86-64 and headless mode. MJ-PACK-001 ends at the verified handoff archive.
