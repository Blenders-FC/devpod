#!/usr/bin/env bash
# Use a fresh destination. Never overwrite the original measurements.
set -eo pipefail
source /opt/ros/jazzy/setup.bash
mkdir "${1:?provide a new output directory}"
out=$(realpath "$1")
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
cmake -S . -B "$out/build"
cmake --build "$out/build"
export GZ_SIM_SYSTEM_PLUGIN_PATH="$out/build:${GZ_SIM_SYSTEM_PLUGIN_PATH:-}"
for mode in supported gravity; do
    python3 -u run.py "$mode" "$out/raw/$mode" 2>&1 | tee "$out/$mode.log"
done
python3 analyze.py "$out/raw" "$out/results"
python3 check.py "$out/raw" | tee "$out/check.txt"
