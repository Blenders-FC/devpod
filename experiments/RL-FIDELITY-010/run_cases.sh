#!/usr/bin/env bash
set -eo pipefail
here=$(cd "$(dirname "$0")" && pwd)
out="${1:?supply a fresh output directory}"
mkdir -p "$out"
for mode in supported gravity extra half; do
    args=("$mode")
    if [[ "$mode" = half ]]; then args=(extra --half-step); fi
    python3 -u "$here/bench.py" "${args[@]}" "$out/$mode" >"$out/$mode.log" 2>&1 || {
        tail -20 "$out/$mode.log" >&2
        exit 1
    }
    grep 'steps verified' "$out/$mode.log"
done
