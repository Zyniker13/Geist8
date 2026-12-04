# Status

- **Current milestone:** M4 done — jokers and wild cards (proposal 0001) delivered and CI green on `758dc41`. **Next milestone: M5 — card-based partnerships (proposal 0005, decision 0018): Sheepshead, Doppelkopf, Klabberjass.**
- **Last done:** M4 closed. Four proposed rulesets (kalooki, canasta, hand-and-foot, contract-rummy) under `proposed-rulesets/0001/` with `docs/notes/*.md`; each passed `scripts/check_proposed.py` and a 1,000-game playtest with zero findings. Melding fix: wilds excluded from natural rank counts in the set branch (no duplicate ids in a meld); `_record_deadwood` also writes `deal.melded` (meld-zone value at `wildsWorth`). `check_proposed` wired into `check.sh`/CI. `check.sh` 144 tests green; CI success on `758dc41` (and on both earlier M4 pushes).
- **Next step:** start M5 per `ROADMAP.md`: read decisions 0005 + 0018, write `docs/proposals/0005-…md` + `schema/proposed/0005-…schema.json`, then interpreter support, then Sheepshead/Doppelkopf/Klabberjass rulesets with notes and 1,000-game playtests.
- **Blocked on:** nothing.
- Pushed 758dc41 (M4 rulesets + checker wiring); CI success.

## Needs the Maintainer

- Nothing yet.

## Log
- 2026-12-04: M4 closed: CI green on 758dc41 (four proposed rulesets, 4×1,000 games clean, checker wired into CI). M5 next: card-based partnerships (Sheepshead, Doppelkopf, Klabberjass).
- 2026-12-04: M4 rulesets: kalooki/canasta/hand-and-foot/contract-rummy under proposed-rulesets/0001/ + docs/notes/*.md (source links, simplifications); each 1,000-game playtest finished clean (findings/*.proposed.summary.json); melding.wilds set-branch de-dup fix (wilds excluded from natural rank counts) + deal.melded var written beside deadwood; check_proposed wired into check.sh/CI; check.sh 144 green locally.
- 2026-12-04: M4 interpreter work: wild-aware melding (substitution in sets/runs, one wild per missing card, ≥1 natural per meld), jokers in deck_cards/rank_index/expr members, wildsWorth param; 6 new tests incl. an end-to-end joker rummy game; check.sh 144 green; commits 99364a2 + c6ed8d3 pushed.
- 2026-12-04: M4 scaffolding: docs/proposals/0001, schema/proposed/0001 (base schema + jokers/wilds only), scripts/check_proposed.py (imports inputs/scripts/consistency.py read-only, swaps SCHEMA_PATH + deck_size).
- 2026-12-04: M3 sweep clean and closed (eb60060, CI green): 34 rulesets × 1,000 games, zero findings; 8 documented exceptions in docs/SUPPORT.md; euchre 1000/1000.
- 2026-12-04: playtester hardening: score-phase detection covers params.award + free effects; `--all` glob fixed; EXCEPTION_IDS exact doc ids + oh-hell/bridge; DEFAULT_BOUND 20k.
- 2026-12-04: patience.turn (russian-bank/spite-and-malice); solitaire.turn (klondike/freecell/spider) legal end-to-end, naive policies do not finish (SUPPORT.md); decision 0005.
- 2026-12-03: durak e2e (beating.turn); golf (draw.turn); sevens e2e via layout.turn; beggar documented unfinishable + decision 0004; war/concentration e2e.
- 2026-12-03: scopa/cassino e2e via fishing.capture (`bfe7040`); president/old-maid/go-fish e2e (`9a7e87e`); rummy/gin/five-hundred e2e via melding.turn (`0c4b146`); crazy-eights e2e via shedding.turn (`aebd4fa`).
- 2026-12-03: oh-hell 100-game finish + spades SUPPORT.md entry; M2 auction/meld games (pinochle, skat); trick-family sweep (whist/pitch/belote/manille/briscola).
- 2026-12-03: game-log format + replay tests (`7180196`); hearts house overlay e2e; M1 done.
- 2026-12-02: M1 expr evaluator, state, loader with overlay patches + tests; M0 skeleton + CI; repo set up with catalogue snapshot in `inputs/`.
