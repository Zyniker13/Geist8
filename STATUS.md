# Status

- **Current milestone:** M2 family 2 (shedding/rummy) — crazy-eights done; rummy next — M1 done (`88d32a1`), M2 family 1 done.
- **Last done:** crazy-eights plays end to end (`aebd4fa`, 73 tests, CI pending): new `shedding.turn` mechanic; engine `sum()` now accepts list args (fixed scoring crash); stock recycle from discard prevents the empty-stock deadlock; 100/100 seeded games finish, exact replay holds.
- **Trick family (done):** hearts(+house), euchre, whist, pitch, belote, manille, briscola, oh-hell, pinochle (std + double-deck), bridge, skat finish; spades documented in `docs/SUPPORT.md` (plays legally, never finishes under symmetric naive play — decision 0002).
- **Next step:** family 2 — rummy, gin-rummy, five-hundred-rummy, president, old-maid, go-fish. Read each ruleset's phases/mechanics first; expect `shedding.turn` to cover several; add mechanics only where needed; one commit series per family, e2e + exact replay tests, SUPPORT.md entries for anything that won't run.
- **Blocked on:** nothing.

## Needs the Maintainer

- Nothing yet.

## Log

- 2026-12-03: crazy-eights e2e via new shedding.turn mechanic (`aebd4fa`); sum() list fix; stock recycle; 73 tests.
- 2026-12-03: oh-hell 100-game finish + spades SUPPORT.md entry (`6dae357`, STATUS `b381daf`); 70 tests. 100-finish bar met for every trick ruleset except spades (documented).
- 2026-12-03: M2 auction/meld games (`6251e63`): pinochle std+double-deck, skat e2e + replay; `meld.declare`, declarer from highest bid, named ladder; 68 tests.
- 2026-12-03: M2 trick-family sweep (`3459cd5`): whist/pitch/belote/manille/briscola e2e + replay; 64 tests.
- 2026-12-03: game-log format + replay tests (`7180196`); snapshot restore (`183ec70`); hearts house overlay e2e (`88d32a1`); 58 tests. M1 done.
- 2026-12-02: M1 expr evaluator, state, loader with overlay patches + tests; CI green.
- 2026-12-02: M0 pushed (`8575b39` skeleton + CI, `32e512c` gitignore fix). Python 3.12, uv, deps jsonschema/pytest per ROADMAP; decision `docs/decisions/0001-toolchain.md`. CI runs took ~6h to appear but all green.
- 2026-12-02: repository set up with README, AGENTS, ROADMAP, STATUS and the catalogue snapshot in `inputs/`.
