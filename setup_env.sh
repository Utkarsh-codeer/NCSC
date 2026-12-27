#!/usr/bin/env bash
# JalDrishti Environment Setup Script
set -e

echo "=== Setting up JalDrishti Environment ==="
PYTHON_BIN=$(which python3 || which python)
echo "Using Python: $PYTHON_BIN"
$PYTHON_BIN --version

if [ ! -d "venv" ]; then
    echo "Creating virtual environment in ./venv ..."
    $PYTHON_BIN -m venv venv
fi

source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

echo "Running automated test suite..."
python -m unittest discover -s tests -p "test_*.py" -v
echo "=== JalDrishti Setup Completed Successfully! ==="
