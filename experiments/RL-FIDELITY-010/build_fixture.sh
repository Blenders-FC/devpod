#!/usr/bin/env bash
set -eo pipefail
here=$(cd "$(dirname "$0")" && pwd)
old="$here/../RL-FIDELITY-009"
dest="${1:?supply a build directory}"
mkdir -p "$dest"
patch -o "$dest/response.cpp" "$old/response.cpp" < "$here/probe.patch"
cp "$old/CMakeLists.txt" "$dest/"
echo "target_include_directories(response PRIVATE \"$here/../../src/op3_reference_actuator/include\")" >> "$dest/CMakeLists.txt"
cmake -S "$dest" -B "$dest/build"
cmake --build "$dest/build"
