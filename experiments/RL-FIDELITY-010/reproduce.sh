#!/usr/bin/env bash
# Run in the Jazzy DevPod after building the packages and sourcing install/setup.bash.
set -eo pipefail
here=$(cd "$(dirname "$0")" && pwd)
old="$here/../RL-FIDELITY-009"
mkdir "${1:?new output directory required}"
out=$(realpath "$1")
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
(cd "$old"; sha256sum --quiet -c SHA256SUMS)
cmake -S "$old" -B "$out/velocity"
cmake --build "$out/velocity"
"$here/build_fixture.sh" "$out/probe"
export BASELINE_PLUGIN="$out/velocity"
export GZ_SIM_SYSTEM_PLUGIN_PATH="$out/probe/build:${GZ_SIM_SYSTEM_PLUGIN_PATH:-}"
"$here/run_cases.sh" "$out/raw"
python3 "$here/compare.py" "$out/raw" "$out/results"
for mode in velocity reference; do
    python3 -u "$here/stack_test.py" "$mode" >"$out/$mode.log" 2>&1
    grep -E 'knee |after rewind' "$out/$mode.log"
done
