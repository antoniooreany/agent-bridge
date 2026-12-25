#!/bin/bash

if [ ! -d ".venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv .venv
fi

.venv/bin/pip install -q -r requirements.txt

if [ "$1" = "test" ]; then
    .venv/bin/pytest
else
    .venv/bin/python -m agent_bridge.cli "$@"
fi
