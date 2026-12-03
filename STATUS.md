# Status

- **Current milestone:** M1 (interpreter core)
- **Last done:** bridge plays under auction.ladder — ladder bids C<D<H<S<NT, doubles/redoubles, contract+declarer set (first of winning side to name the strain), all-pass redeal, `bridge.score`/`bridge.honors` helpers, chicago overlay plays 4 deals to a result, replay exact. Engine fixes: trick rotation from the leader (was lowest seat), trick_number reset per deal, trick-play `tricks: N` gate, scalar vars unbox key 0, `playedBy` selector, namespaced `bridge.*` calls (`80ebfaf`, CI green; 46 tests).
- **Last done:** cribbage plays end to end — discard to crib (2 each), starter cut, pegging with go/count reset, sequential show scoring via `cribbage.handScore`, end check when-score ≥ target 121 (seed 2: 25 deals, 125–100). Engine fixes: `_advance` gates for `show` and `count-play`, `_on_phase_enter` hook, `_end_when`/`_finish` load defs (crash `unknown function 'target'`), score award binds `seat` (`cc2e8a7`, CI green; 50 tests).
- **Next step:** M1 acceptance check: unit tests cover deal, phase changes, overlays for the five `inputs/examples/` games, and log replay is exact (`gamelog.py` + tests, `7180196`). If all green, declare M1 done and start M2 trick-taking (Spades first).
- **Blocked on:** nothing.

## Needs the Maintainer

- Nothing yet.

## Log

- 2026-12-03: cribbage end-to-end (`cc2e8a7`): show mechanic, starter cut, pegging go/settle, `_end_when`/`_finish` defs, count-play/show advance gates; 50 tests.
- 2026-12-02: M1 expr evaluator (`parlorlab/expr.py`) + tests; state (`state.py`); loader with overlay patches (`load.py`) + tests. CI green on both pushes.
- 2026-12-02: M0 pushed (`8575b39` skeleton + CI, `32e512c` gitignore fix). Python 3.12, uv, deps jsonschema/pytest per ROADMAP; decision `docs/decisions/0001-toolchain.md`. CI runs took ~6h to appear but all green.
- 2026-12-02: repository set up with README, AGENTS, ROADMAP, STATUS and the catalogue snapshot in `inputs/`.
