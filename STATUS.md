# Status

- **Current milestone:** M4 — jokers and wild cards (proposal 0001). Unblocks Canasta, Hand and Foot, Contract Rummy, Kalooki fully (decisions 0021, 0028–0030, 0042, 0043); Five Hundred and Bid Whist stay partially blocked (declarer choice, kitty) and get no rulesets.
- **Last done:** interpreter support pushed (`99364a2` + `c6ed8d3`): `deck.jokers` materialises Joker1..N; joker-aware rank/suit in context/expr/melding; `deck.wilds` ids act as wilds; `all_melds`/`best_melds` substitute wilds into sets and runs; `wildsWorth` prices melded wilds (cached per ruleset+worth). Proposal doc + proposed schema (deckSpec.jokers 0–4, deckSpec.wilds array) + `scripts/check_proposed.py` harness pushed. 144 tests green locally before push; harness probes: joker deck OK, `jokers: 99` correctly rejected.
- **Next step:** commit + push the four proposed rulesets, notes, findings, checker wiring; then watch CI and close M4.
- **Blocked on:** nothing.
- Pushed eb60060..c6ed8d3 (interpreter + proposal/schema/harness); CI run queued on c6ed8d3, poller proc_fae2d8d102a4 watching.

## Needs the Maintainer

- Nothing yet.

## Log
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
