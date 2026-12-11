#!/bin/sh
# Parlor Rules Lab: the same checks CI runs on ubuntu-latest.
# Usage: scripts/check.sh
set -eu
cd "$(dirname "$0")/.."

uv run --frozen python -m ruff check parlorlab tests scripts
uv run --frozen python -m ruff format --check parlorlab tests scripts
uv run --frozen python -m mypy parlorlab
uv run --frozen python -m pytest -q tests
# The snapshot's own checker, run against inputs/.
uv run --frozen python inputs/scripts/consistency.py
# The proposed-schema checker for proposed-rulesets/ (proposal 0001).
uv run --frozen python scripts/check_proposed.py
# M17: the Coverage block of docs/SUMMARY.md is generated from the playtest
# summaries; --check fails if a hand-edited count disagrees with the record.
uv run --frozen python scripts/gen_coverage.py --check
