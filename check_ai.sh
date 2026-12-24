#!/bin/bash
# Check for existing .ai files
AI_DIR="/home/ws/.ai"
if [ -d "$AI_DIR" ]; then
    echo ".ai directory exists with files:"
    ls -la "$AI_DIR" | grep "^-"
else
    echo ".ai directory does not exist"
fi

# Check docs/architecture directory
ARCH_DOCS="/home/ws/docs/architecture"
if [ -d "$ARCH_DOCS" ]; then
    echo "docs/architecture directory exists with files:"
    ls -la "$ARCH_DOCS" | grep "^-"
else
    echo "docs/architecture directory does not exist"
fi
