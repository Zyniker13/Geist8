# Status

- **Current milestone:** M2 (families: trick-taking first) — M1 criteria met and shown (`88d32a1`, 58 tests, CI green).
- **Last done:** bridge plays under auction.ladder — ladder bids C<D<H<S<NT, doubles/redoubles, contract+declarer set (first of winning side to name the strain), all-pass redeal, `bridge.score`/`bridge.honors` helpers, chicago overlay plays 4 deals to a result, replay exact. Engine fixes: trick rotation from the leader (was lowest seat), trick_number reset per deal, trick-play `tricks: N` gate, scalar vars unbox key 0, `playedBy` selector, namespaced `bridge.*` calls (`80ebfaf`, CI green; 46 tests).
- **Last done:** cribbage plays end to end — discard to crib (2 each), starter cut, pegging with go/count reset, sequential show scoring via `cribbage.handScore`, end check when-score ≥ target 121 (seed 2: 25 deals, 125–100). Engine fixes: `_advance` gates for `show` and `count-play`, `_on_phase_enter` hook, `_end_when`/`_finish` load defs (crash `unknown function 'target'`), score award binds `seat` (`cc2e8a7`, CI green; 50 tests).
- **Last done:** hearts with the house overlay (`hearts.house-example.house`) plays end to end — jackOfDiamonds true, passSchedule leftRightAcrossAcross, target 50; seed 5 finishes in 448 moves, replay exact, log records the overlay path (`88d32a1`, CI green; 58 tests).
- **Next step:** M1 acceptance: all five `inputs/examples/` games now have end-to-end + replay tests (hearts, hearts-house, euchre, bridge+chicago, cribbage) plus gamelog round-trip/replay tests — M1 done criteria met. Start M2 trick-taking: Spades first (read `inputs/rulesets/spades*.ruleset.json`, run 100 seeded games).
- **Blocked on:** nothing.

## Needs the Maintainer

- Nothing yet.

## Log

- 2026-12-03: game-log format + replay tests (`7180196`); snapshot restore (`183ec70`); hearts house overlay e2e (`88d32a1`); 58 tests. M1 criteria met.
- 2026-12-02: M1 expr evaluator (`parlorlab/expr.py`) + tests; state (`state.py`); loader with overlay patches (`load.py`) + tests. CI green on both pushes.
- 2026-12-02: M0 pushed (`8575b39` skeleton + CI, `32e512c` gitignore fix). Python 3.12, uv, deps jsonschema/pytest per ROADMAP; decision `docs/decisions/0001-toolchain.md`. CI runs took ~6h to appear but all green.
- 2026-12-02: repository set up with README, AGENTS, ROADMAP, STATUS and the catalogue snapshot in `inputs/`.
