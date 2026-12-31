# MJ-PERF-001 — Native MuJoCo CPU baseline

Completed 2026-12-30, host Ryzen 7 5800H. The objective was to run and measure the existing OP3 walking policy using native CPU MuJoCo before any ROS integration. The host reference uses MJX-JAX and the workspace actor is NumPy-only. Reused the actor and preserved the reference model, actuator settings, control timing, observation history, and reset state.

[Benchmark and migration report](../../experiments/MJ-PERF-001/MJ-PERF-001.md) records the exact execution commands, versions, asset hashes, control contract, metrics and scope.

- Native physics and policy ran at 161.70× real time. Passive viewer reached 86.36×. Software RGB was rendering-bound at 0.85× for 25 Hz and reached 1.62× at 12.5 Hz.
- Both backends completed 500 cycles each of forward and turning with matching initial conditions. NumPy actor replay agreed within 3.88e-7. Paired native runs were 11–13× faster than steady-state CPU MJX-JAX. Compilation was measured separately.
- All persisted benchmark modes and reference comparison commands exited zero. An initial passive viewer teardown segfault was corrected by waiting for the GUI thread after timing. JAX emitted a NumPy FutureWarning from MJX scan during compilation.
- An isolated MuJoCo core plus NumPy import environment completed the forward walk. A staging trial using only the specified XML and STL assets exactly reproduced its motion summary.
- Modified files are the two benchmark scripts, requirements, report and seven JSON results under `experiments/MJ-PERF-001/`, plus this record and `CURRENT_TASK.md`, `PROGRESS.md` and `NEXT_STEPS.md`.
- Host `/home/ws` was unavailable. The checkout supplied the standalone actor. DevPod remains runtime-unverified. For any separately authorized migration, stage the documented assets and rerun the host benchmark commands with DevPod paths before integration. No further work in MJ-PERF-001.
