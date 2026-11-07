#!/bin/bash

set -Eeuo pipefail

# ==========================================
# Workspace configuration
# ==========================================

WORKSPACE="${1:-}"

if [[ -z "$WORKSPACE" ]]; then
    echo "ERROR: Workspace path was not provided."
    echo "Usage: bash post-create.sh /home/ws"
    exit 1
fi

if [[ ! -d "$WORKSPACE" ]]; then
    echo "ERROR: Workspace directory does not exist: $WORKSPACE"
    exit 1
fi

echo "=========================================="
echo "Initializing workspace: $WORKSPACE"
echo "=========================================="

cd "$WORKSPACE"

# ==========================================
# Import repositories
# ==========================================

echo "[1/4] Importing repositories..."

mkdir -p src

if [[ ! -f repos.repos ]]; then
    echo "ERROR: repos.repos not found in $WORKSPACE"
    exit 1
fi

vcs import --skip-existing src < repos.repos

# ==========================================
# Update rosdep
# ==========================================

echo "[2/4] Updating rosdep..."

rosdep update

# ==========================================
# Install dependencies
# ==========================================

echo "[3/4] Installing ROS dependencies..."

sudo apt-get update

rosdep install \
    --from-paths src \
    --ignore-src \
    -r -y \
    --rosdistro jazzy

# ==========================================
# Finish
# ==========================================

echo "[4/4] Workspace initialization complete!"

echo "Workspace: $WORKSPACE"
echo "=========================================="