#!/usr/bin/env bash
# JalDrishti Environment Setup Script
# Configures 100% Free & Open-Source Python Environment for NCSC 2026-2027

set -e

echo "=== Setting up JalDrishti (जल-दृष्टि) Environment ==="

# Check Python version
PYTHON_BIN=$(which python3 || which python)
echo "Using Python: $PYTHON_BIN"
$PYTHON_BIN --version

# Create virtual environment if not already present
if [ ! -d "venv" ]; then
    echo "Creating virtual environment in ./venv ..."
    $PYTHON_BIN -m venv venv
fi

# Activate virtual environment
source venv/bin/activate
echo "Virtual environment activated."

# Upgrade pip
pip install --upgrade pip

# Install dependencies
echo "Installing open-source dependencies from requirements.txt ..."
pip install -r requirements.txt

# Run unit tests to verify installation
echo "Running test suite to verify module correctness ..."
pytest tests/ -v

echo "=== JalDrishti Setup Completed Successfully! ==="
