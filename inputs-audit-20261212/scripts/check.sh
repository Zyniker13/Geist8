#!/bin/sh
# Validate every ruleset and overlay file: schema + consistency.
# CI runs this on ubuntu-latest. Usage: scripts/check.sh
set -eu
cd "$(dirname "$0")/.."

PY=python3
if [ -x .venv/bin/python ]; then
  PY=.venv/bin/python
fi

if ! "$PY" -c 'import jsonschema' >/dev/null 2>&1; then
  echo "check: jsonschema is not installed; run: python3 -m venv .venv && .venv/bin/pip install jsonschema" >&2
  exit 1
fi

"$PY" scripts/consistency.py
