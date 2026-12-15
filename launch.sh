#!/bin/bash
# Launch Linux Typing Academy from source.
# Uses the project virtual environment if present, else python3.
set -e
cd "$(dirname "$0")"
if [ -x ".venv/bin/python" ]; then
    exec .venv/bin/python -m app.main "$@"
else
    exec python3 -m app.main "$@"
fi
