# Status

- **Current milestone:** M0
- **Last done:** M0 pushed — package skeleton, `scripts/check.sh` (ruff, mypy, pytest, snapshot checker: 37 files OK), CI pinned to SHAs (2026-12-02).
- **Next step:** wait for CI on `32e512c`, then M1: interpreter core (load ruleset, deck build, deal, phases; `legal_moves`/`apply` pure over immutable state; JSON game log).
- **Blocked on:** nothing.

## Needs the Maintainer

- Nothing yet.

## Log

- 2026-12-02: M0 pushed (`8575b39` skeleton + CI, `32e512c` gitignore fix). Python 3.12, uv, deps jsonschema/pytest per ROADMAP; decision `docs/decisions/0001-toolchain.md`.
- 2026-12-02: repository set up with README, AGENTS, ROADMAP, STATUS and the catalogue snapshot in `inputs/`.
