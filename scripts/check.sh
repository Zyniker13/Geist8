#!/bin/sh
# Parlor Rules Lab: the same checks CI runs on ubuntu-latest.
# Usage: scripts/check.sh
set -eu
cd "$(dirname "$0")/.."

uv run --frozen python -m ruff check parlorlab tests scripts
uv run --frozen python -m ruff format --check parlorlab tests scripts
uv run --frozen python -m mypy parlorlab
uv run --frozen python -m pytest -q tests
# The snapshot's own checker, run against the catalogue snapshot (PARLOR_INPUTS).
uv run --frozen python -c "from parlorlab.paths import INPUTS; import runpy, sys; sys.argv=[str(INPUTS/'scripts'/'consistency.py')]; runpy.run_path(str(INPUTS/'scripts'/'consistency.py'), run_name='__main__')"
# The proposed-schema checker for proposed-rulesets/ (proposal 0001).
uv run --frozen python scripts/check_proposed.py
# M17: the Coverage block of docs/SUMMARY.md is generated from the playtest
# summaries; --check fails if a hand-edited count disagrees with the record.
uv run --frozen python scripts/gen_coverage.py --check
