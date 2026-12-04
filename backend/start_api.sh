#!/usr/bin/env bash
# Start the Aquila API on the head node.
#
#   ./start_api.sh              real boards (only the Aquila pool is touched)
#   ./start_api.sh --simulate   simulated boards, never touches the cluster
#
# Python: uses $AQUILA_PYTHON, else ./env, else python3 (needs requirements.txt).
cd "$(dirname "$0")"

if [ "$1" = "--simulate" ]; then
  export AQUILA_SIMULATE=1   # state goes to ./data-sim, never mixed with ./data
fi

PY="${AQUILA_PYTHON:-}"
if [ -z "$PY" ]; then
  if [ -x env/bin/python ]; then PY=env/bin/python; else PY=python3; fi
fi

exec "$PY" -m uvicorn app:app --host "${AQUILA_API_HOST:-0.0.0.0}" --port "${AQUILA_API_PORT:-8432}"
