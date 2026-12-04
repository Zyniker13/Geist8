# Status

- **Current milestone:** M5 — card-based partnerships (proposal 0005, decision 0018). Proposal + schema + interpreter support pushed; Doppelkopf/Klabberjass rulesets next.
- **Last done:** `c1ec2d6`: `teams: "assigned"` in `load.py` (numTeams, default 2); `context.py` resolves `team()`/`partner()`/`opponents()` from a seat-scoped var (named `team`, or any seat-scoped var with `assigns: true`; unset seats fall back to seat % num_teams; `team(None)` stays 0); `_team_of_seat` evaluates `team(seat)` for assigned rulesets only — pre-0005 attribution unchanged everywhere else (oh-hell/belote regression caught and fixed). 4 new tests; check.sh 148 green.
- **Next step:** write `proposed-rulesets/0005/doppelkopf.ruleset.json` and `klabberjass.ruleset.json` with `docs/notes/0005-*.md`, then 1,000-game playtests each, then check.sh + push + CI.
- **Design note for the rulesets:** assignment rides ordinary effects (`set seat.team[s] to contains(hand(s),'QC') ? 1 : 0`); the assigned var must declare `"initial": "null"` (0 is a real team). ctx must be rebuilt after effects (immutable state). Klabberjass's deal-until-two-aces is approximated by a fixed deal + assignment from ace holdings (documented divergence). Sheepshead rides M6 (picker/called-ace choice = decision 0004 class).
- **Blocked on:** nothing.

## Needs the Maintainer

- Nothing yet.

## Log
- 2026-12-04: Proposal 0005 + schema pushed (e35fd1d, CI green). Engine support pushed (c1ec2d6): teams assigned mode + team/partner/opponents assigned-var resolution + assigned-only _team_of_seat; 4 tests; check.sh 148 green.
- 2026-12-04: M4 closed: CI green on 758dc41 (four proposed rulesets, 4×1,000 games clean, checker wired into CI). M5 next: card-based partnerships.
- 2026-12-04: M4 rulesets: kalooki/canasta/hand-and-foot/contract-rummy under proposed-rulesets/0001/ + docs/notes/*.md (source links, simplifications); each 1,000-game playtest finished clean; melding.wilds set-branch de-dup fix + deal.melded var; check_proposed wired into check.sh/CI.
- 2026-12-04: M4 interpreter work: wild-aware melding, jokers in deck_cards/rank_index/expr members, wildsWorth param; 6 new tests incl. an end-to-end joker rummy game.
- 2026-12-04: M4 scaffolding: docs/proposals/0001, schema/proposed/0001, scripts/check_proposed.py (imports snapshot checker read-only, swaps SCHEMA_PATH + deck_size).
- 2026-12-04: M3 sweep clean and closed (eb60060, CI green): 34 rulesets × 1,000 games, zero findings; 8 documented exceptions in docs/SUPPORT.md; euchre 1000/1000.
- 2026-12-04: playtester hardening: score-phase detection covers params.award + free effects; `--all` glob fixed; EXCEPTION_IDS exact doc ids + oh-hell/bridge; DEFAULT_BOUND 20k.
- 2026-12-04: patience.turn (russian-bank/spite-and-malice); solitaire.turn (klondike/freecell/spider) legal end-to-end, naive policies do not finish (SUPPORT.md); decision 0005.
- 2026-12-03: durak e2e (beating.turn); golf (draw.turn); sevens e2e via layout.turn; beggar documented unfinishable + decision 0004; war/concentration e2e.
- 2026-12-03: scopa/cassino e2e via fishing.capture (`bfe7040`); president/old-maid/go-fish e2e (`9a7e87e`); rummy/gin/five-hundred e2e via melding.turn (`0c4b146`); crazy-eights e2e via shedding.turn (`aebd4fa`).
- 2026-12-03: oh-hell 100-game finish + spades SUPPORT.md entry; M2 auction/meld games (pinochle, skat); trick-family sweep (whist/pitch/belote/manille/briscola).
- 2026-12-03: game-log format + replay tests (`7180196`); hearts house overlay e2e; M1 done.
- 2026-12-02: M1 expr evaluator, state, loader with overlay patches + tests; M0 skeleton + CI; repo set up with catalogue snapshot in `inputs/`.
