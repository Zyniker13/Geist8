# Status

- **Current milestone:** M8 — out-of-turn auction actions (Coinche, decision 0006). Engine `anyTime` per-call-id guard + `after` per-call; surcoinche reply round added; coinche ruleset 1000/1000 clean.
- **Last done (M8 fix):** per-id `anytime_spent` set (was single boolean), `after` read from the call (was block), coinche `anyTime` gains `after: surcoinche-round`; ruleset adds a `surcoinche-round` with `pass`/`surcoinche` calls and `rotateTo` the declarer; 4/4 anytime tests pass; coinche 1000/1000 finished clean.
- **Last done (M7):** (all 12 proposed rulesets verified at 1,000 games with true coverage; kalooki summary `3a4d133`). M8: `_anytime_moves`/`_apply_anytime_call` in `parlorlab/auction.py` — anyTime calls offered to every seat gated by `allowed` (seat bound), run `sets` without advancing rotation, `closes` evaluated after a context re-build (staleness class of the M6 fix), `mech["anytime_spent"]` single-shot guard; `proposed-rulesets/0006/coinche.ruleset.json` 1000/1000 finished clean, `rules_total 8`, `phases_missing []`/`rules_missing []`; notes `docs/notes/0006-coinche.md`.
- **Next step (M8):** M8 closed — CI check; then M9 tarot (0015, 0044).
- **M6 state:** M6 closed — CI green on `8890765`/`6742f14` (engine rotateTo/skipWhen/round-allPass, phase before-effects, deal-var reset + ctx-refresh fixes, schafkopf/napoleon rulesets 1000/1000 clean each, notes, decision 0006 no-schema-delta).
- **Design notes:** `end.when` must use method-form folds (`seats().exists(p, …)`), not `exists(p, seats(), …)` — the free-function form is not in the grammar. DSL detail: `{if, set}` flat is a no-op; nest `set` under `then`. **Latent score-phase bug fixed:** `run_effects` now re-targets the eval context after each effect that changes state (`ctx.refresh`); before, a score phase's `set dealPoints` followed by `add match.score += dealPoints` read the PRE-effect value (hearts scored from the stale previous-deal table — only passed tests because the stale value was nonzero; the deal-var reset zeroed it and exposed the bug). Vars read back via the ctx now chain correctly. **rankIndex contract:** never read `orders.natural` positionally in defs; give strength defs their own rank chains (decision 0012). No `argmax`; `seats().max(p, …)` returns the value — winner selection: `seats().filter(p, deal.cardPoints[p] == seats().max(q, deal.cardPoints[q]))[0]`.
- **Blocked on:** nothing.

## Needs the Maintainer

- Catalogue finding (no action expected, FYI): `findings/catalogue-strength-defs-assume-ace-high.json` — eight Geist3 snapshot rulesets mis-rank the ace in trick strength (bare `rankIndex` under an A-high game). Fixed only on the Geist8 side; `inputs/` is read-only.

## Log
- 2026-12-04: M8 closed — surface `after` per call + per-id anyTime guard + surcoinche-round (`355cb86`).
- 2026-12-04: M8 opened: anyTime auction calls (engine, test-first `tests/test_anytime_calls.py` 3 tests) + coinche ruleset draft; 1000/1000 clean, `rules_missing []`; notes 0006-coinche. Kalooki summary committed `3a4d133` (M7 fully closed — 12/12 proposed rulesets verified).
- 2026-12-04: M7 1000-game runs for tute/schnapsen/sixty-six clean with true coverage (summaries `304bef5`); kalooki rerun in flight; CI success on `4252ffd`.
- 2026-12-04: coverage false positives fixed (test-first `d4c56fe` + format `4252ffd`, 163 tests green): phases_missing now phase-ID based with deal-on-start/score-on-finish; structural rule tags count as reached. 11 proposed rulesets re-verified at 1000 games.
- 2026-12-04: rankIndex decision 0012 + climbing fix + finding pushed (`61d16bf`); five proposed rulesets re-aligned with rank chains (`5f58085`); schnapsen draft pushed (`54a20f1`). check.sh 160 tests green.
- 2026-12-04: M7 engine pushed `53d40b7` — follow.mode overtake/beatLed + closeStock + drawAfterTrick.when; test_overtake 3 tests; check.sh green 153 tests before push.
- 2026-12-04: M6 closed — CI success on 8890765 + 6742f14. Decision 0006 (no schema delta), proposal 0004 allPass section, STATUS push. M7 recon: playAllowed exprs see live trick + hand(s) folds; _trick_winner simulation resolves must-beat; closeStock/activate planned.
- 2026-12-04: M6 drafted + check.sh green (150 tests, consistency 8/8). Engine: auction rotateTo/skipWhen/round-allPass, phase before-effects, deal-var reset (test-first), ctx refresh in run_effects (latent score-phase read bug). Rulesets: schafkopf (0004) 1000/1000 clean, napoleon (0020) 200/200 + 1000 in flight; notes written for both.
- 2026-12-04: M5 playtest summaries committed (a460f6d). M6 engine work drafted (auction rotateTo/skipWhen/round-allPass; phase before effects; deal-var reset bug fix test-first); schafkopf + napoleon rulesets + notes drafted; schafkopf 1000/1000 clean.
- 2026-12-04: M5 closed: CI green on 7247b90 + STATUS push. M6 next: declarer choices after the bid (Bavarian Schafkopf, Napoleon).
- 2026-12-04: M5 rulesets pushed (7247b90): doppelkopf + klabberjass under proposed-rulesets/0005/ + docs/notes/*.md; both check_proposed OK and 1,000/1,000 playtests clean.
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
