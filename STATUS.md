# Status

- **Current milestone:** M7 — forced overtake/overtrump + closing the stock (decisions 0011, 0016: Tute, Schnapsen, Sixty-Six). Engine + Tute + Schnapsen + Sixty-Six drafts pushed (`40d7199`, unpushed? — verify), 1000-game summaries committed.
- **Last done:** playtest coverage false positives FIXED (test-first, `tests/test_playtest_coverage.py` 3 tests): `phases_missing` compared int phase_index against doc phase-ID strings and could never succeed, and deal/score phases are consumed inside new_game/final-apply so no phase_index snapshot sees them (now: visited-when-observed + deal-on-start + score-on-finish); `rules_missing` counted only effect-list rules that RAN (structural `rule` tags on phases/params/end now count via `_structural_rule_ids`). Tute/Hearts/Belote/President/Euchre/Schnapsen probe-clean at 20 games each. Unpushed commit with this fix pending check.sh.
- **Next step (M7):** run scripts/check.sh, push the coverage fix; confirm 40d7199/a1325f3 pushed; CI check; then M7 sweep regeneration (docs/PLAYTEST.md) and close M7.
- **M6 state:** M6 closed — CI green on `8890765`/`6742f14` (engine rotateTo/skipWhen/round-allPass, phase before-effects, deal-var reset + ctx-refresh fixes, schafkopf/napoleon rulesets 1000/1000 clean each, notes, decision 0006 no-schema-delta).
- **Design notes:** `end.when` must use method-form folds (`seats().exists(p, …)`), not `exists(p, seats(), …)` — the free-function form is not in the grammar. DSL detail: `{if, set}` flat is a no-op; nest `set` under `then`. **Latent score-phase bug fixed:** `run_effects` now re-targets the eval context after each effect that changes state (`ctx.refresh`); before, a score phase's `set dealPoints` followed by `add match.score += dealPoints` read the PRE-effect value (hearts scored from the stale previous-deal table — only passed tests because the stale value was nonzero; the deal-var reset zeroed it and exposed the bug). Vars read back via the ctx now chain correctly. **rankIndex contract:** never read `orders.natural` positionally in defs; give strength defs their own rank chains (decision 0012). No `argmax`; `seats().max(p, …)` returns the value — winner selection: `seats().filter(p, deal.cardPoints[p] == seats().max(q, deal.cardPoints[q]))[0]`.
- **Blocked on:** nothing.

## Needs the Maintainer

- Catalogue finding (no action expected, FYI): `findings/catalogue-strength-defs-assume-ace-high.json` — eight Geist3 snapshot rulesets mis-rank the ace in trick strength (bare `rankIndex` under an A-high game). Fixed only on the Geist8 side; `inputs/` is read-only.

## Log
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
