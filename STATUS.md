# Status

- **Current milestone:** M1 (interpreter core)
- **Last done:** euchre plays end to end — auction.rounds (order-up/name-trump/all-pass redeal), exchange.kitty, bower trump via suitOf/strength defs, alone-seat exclusion, team scoring to 10, seeded replay exact (`c3a7939`, CI green; 40 tests).
- **Next step:** M1 remaining: bridge (auction.ladder, dummy, bridge.score builtin), cribbage (show/meld counting), JSON game-log format + replay tool.
- **Blocked on:** nothing.

## Needs the Maintainer

- Nothing yet.

## Log

- 2026-12-02: M1 expr evaluator (`parlorlab/expr.py`) + tests; state (`state.py`); loader with overlay patches (`load.py`) + tests. CI green on both pushes.
- 2026-12-02: M0 pushed (`8575b39` skeleton + CI, `32e512c` gitignore fix). Python 3.12, uv, deps jsonschema/pytest per ROADMAP; decision `docs/decisions/0001-toolchain.md`. CI runs took ~6h to appear but all green.
- 2026-12-02: repository set up with README, AGENTS, ROADMAP, STATUS and the catalogue snapshot in `inputs/`.
