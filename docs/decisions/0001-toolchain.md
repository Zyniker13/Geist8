# Project decisions

- 2026-12-02: Python 3.12 with `uv`; dependencies `jsonschema` and `pytest` only, per `ROADMAP.md` fixed choices. `scripts/check.sh` runs the vendored checker against `inputs/` plus ruff, mypy, and pytest. Nothing beyond the roadmap choices yet.
