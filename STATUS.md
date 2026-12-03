# Status

- **Current milestone:** M2 family 3 (fishing/capture: scopa, cassino) done — next family 4 (patience/rest: klondike, freecell, spider, golf, sevens, russian-bank, spite-and-malice, war, beggar-my-neighbor, concentration, durak) — M1, family 1, family 2 done.
- **Last done:** scopa/cassino end to end (`bfe7040`, 87 tests, CI pending): new fishing.capture mechanic (play one card, capture equal value or set-sum, sweep, refill, leftover to last capturer); loader tolerates the catalogue's extra trailing paren in captureValue chains (trick._balance_parens); expr max/min folds with filter, contains, scopa.prime + cassino big/little-casino helpers, pile/table/stock lookups; empty-handed seats skipped so odd refills can't stall; both 100/100 seeded, exact replay + card conservation tested.
- **Trick family (done):** hearts(+house), euchre, whist, pitch, belote, manille, briscola, oh-hell, pinochle (std + double-deck), bridge, skat finish; spades documented in `docs/SUPPORT.md` (plays legally, never finishes under symmetric naive play — decision 0002).
- **Next step:** M2 family 4 (patience/rest): survey the 12 remaining rulesets' mechanics, build what's shared (patience tableau? war loop? memory pairs?), then e2e + replay tests per game; SUPPORT.md entries for anything that won't run.
- **Blocked on:** nothing.

## Needs the Maintainer

- Nothing yet.

## Log

- 2026-12-03: scopa/cassino e2e via new fishing.capture mechanic (`bfe7040`); _balance_parens loader tolerance for catalogue captureValue; expr max/min folds + scopa/cassino helpers; empty-hand skip; 87 tests.
- 2026-12-03: president/old-maid/go-fish e2e via climbing.round / passing.turn / fishing.turn (`9a7e87e`); continuous end-check defers to pending score phase; winner() trick fallback; 84 tests.
- 2026-12-03: rummy/gin/five-hundred e2e via new melding.turn mechanic (`0c4b146`); isGin/loser()/melds() builtins; list .cards in expr; 80 tests.
- 2026-12-03: crazy-eights e2e via new shedding.turn mechanic (`aebd4fa`); sum() list fix; stock recycle; 73 tests. CI confirmed green (`b25a0f9`).
- 2026-12-03: oh-hell 100-game finish + spades SUPPORT.md entry (`6dae357`, STATUS `b381daf`); 70 tests. 100-finish bar met for every trick ruleset except spades (documented).
- 2026-12-03: M2 auction/meld games (`6251e63`): pinochle std+double-deck, skat e2e + replay; `meld.declare`, declarer from highest bid, named ladder; 68 tests.
- 2026-12-03: M2 trick-family sweep (`3459cd5`): whist/pitch/belote/manille/briscola e2e + replay; 64 tests.
- 2026-12-03: game-log format + replay tests (`7180196`); snapshot restore (`183ec70`); hearts house overlay e2e (`88d32a1`); 58 tests. M1 done.
- 2026-12-02: M1 expr evaluator, state, loader with overlay patches + tests; CI green.
- 2026-12-02: M0 pushed (`8575b39` skeleton + CI, `32e512c` gitignore fix). Python 3.12, uv, deps jsonschema/pytest per ROADMAP; decision `docs/decisions/0001-toolchain.md`. CI runs took ~6h to appear but all green.
- 2026-12-02: repository set up with README, AGENTS, ROADMAP, STATUS and the catalogue snapshot in `inputs/`.
