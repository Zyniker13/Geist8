# Status

- **Current milestone:** M2 (trick-taking family nearly done; then shedding/rummy) — M1 done (`88d32a1`).
- **Last done:** spades + oh-hell resolved (`6dae357`, 70 tests local, CI pending): oh-hell finishes 100/100 games under first-legal play (all-zero bids → every ducked trick exact); spades scores rule-exactly but provably cannot reach its target under symmetric naive play (bag-accrual treadmill: bags ≥ |13−Σbids| per deal; ducking field lets the leader win; -100 penalty every ~4 deals; 9 policy variants × 8 seeds, 0 finishes) → documented in `docs/SUPPORT.md` + decision 0002, tested as legal end-to-end play (25+ scoring cycles) instead of a finish.
- **Trick family status:** hearts(+house), euchre, whist, pitch, belote, manille, briscola, oh-hell, pinochle (std + double-deck), bridge, skat all finish; spades plays legally, finish documented as out of reach for naive policies in SUPPORT.md.
- **Next step:** M2 remaining trick rulesets are done modulo spades; sweep-check remaining trick-family files for uncovered mechanics, then start family 2 (shedding/rummy): crazy-eights, rummy, gin-rummy, five-hundred-rummy, president, old-maid, go-fish — one commit series, e2e + replay tests, SUPPORT.md entries for anything that won't run.
- **Blocked on:** nothing.

## Needs the Maintainer

- Nothing yet.

## Log

- 2026-12-03: oh-hell 100-game finish + spades SUPPORT.md entry (`6dae357`); 70 tests. 100-finish bar met for every trick ruleset except spades (documented).
- 2026-12-03: M2 auction/meld games (`6251e63`): pinochle std+double-deck, skat e2e + replay; `meld.declare`, declarer from highest bid, named ladder; 68 tests.
- 2026-12-03: M2 trick-family sweep (`3459cd5`): whist/pitch/belote/manille/briscola e2e + replay; 64 tests.
- 2026-12-03: game-log format + replay tests (`7180196`); snapshot restore (`183ec70`); hearts house overlay e2e (`88d32a1`); 58 tests. M1 done.
- 2026-12-02: M1 expr evaluator, state, loader with overlay patches + tests; CI green.
- 2026-12-02: M0 pushed (`8575b39` skeleton + CI, `32e512c` gitignore fix). Python 3.12, uv, deps jsonschema/pytest per ROADMAP; decision `docs/decisions/0001-toolchain.md`. CI runs took ~6h to appear but all green.
- 2026-12-02: repository set up with README, AGENTS, ROADMAP, STATUS and the catalogue snapshot in `inputs/`.
