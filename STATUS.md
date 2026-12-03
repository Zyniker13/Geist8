# Status

- **Current milestone:** M1 (interpreter core)
- **Last done:** hearts plays end to end — deal, pass, 13 tricks/deal, trick winner, hearts-broken rule, shooting-the-moon effects, score, end at 100+, seeded replay exact (`e182b41`, CI green; 36 tests).
- **Next step:** M1 remaining: euchre + bridge trick-play variants (trump via suitOf def, dummy, auction.ladder), cribbage, JSON game-log file format + replay tool.
- **Blocked on:** nothing.

## Needs the Maintainer

- Nothing yet.

## Log

- 2026-12-02: M1 expr evaluator (`parlorlab/expr.py`) + tests; state (`state.py`); loader with overlay patches (`load.py`) + tests. CI green on both pushes.
- 2026-12-02: M0 pushed (`8575b39` skeleton + CI, `32e512c` gitignore fix). Python 3.12, uv, deps jsonschema/pytest per ROADMAP; decision `docs/decisions/0001-toolchain.md`. CI runs took ~6h to appear but all green.
- 2026-12-02: repository set up with README, AGENTS, ROADMAP, STATUS and the catalogue snapshot in `inputs/`.
