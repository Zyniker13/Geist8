# Status

- **Current milestone:** M1 (interpreter core)
- **Last done:** M0 green (CI); M1 in progress — expr evaluator, state values, ruleset/overlay loading all tested & pushed (`c27de28`, `83abab0`).
- **Next step:** M1 remaining: deal + seat/dealer setup, phase stepping, `legal_moves`/`apply` for the 4 example games (hearts, euchre, bridge, cribbage), JSON game log + replay.
- **Blocked on:** nothing.

## Needs the Maintainer

- Nothing yet.

## Log

- 2026-12-02: M1 expr evaluator (`parlorlab/expr.py`) + tests; state (`state.py`); loader with overlay patches (`load.py`) + tests. CI green on both pushes.
- 2026-12-02: M0 pushed (`8575b39` skeleton + CI, `32e512c` gitignore fix). Python 3.12, uv, deps jsonschema/pytest per ROADMAP; decision `docs/decisions/0001-toolchain.md`. CI runs took ~6h to appear but all green.
- 2026-12-02: repository set up with README, AGENTS, ROADMAP, STATUS and the catalogue snapshot in `inputs/`.
