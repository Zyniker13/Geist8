# Status

- **Current milestone:** M3 playtester — `parlorlab/playtest.py` + CLI, score guard, rule coverage, exceptions. Sweeps run clean; finishing this milestone's artifacts.
- **Last done:** euchre no-legal-move wedge fixed (2 gaps): (1) expr evaluator had no no-arg `size()` on lists — `zone('upcard').size() == 1` threw, and phase gating swallowed the exception; (2) phase `when`/`skipIf` was never evaluated — added `_phase_satisfied`/`_skip_unsatisfied` called at every phase-entry point (`_enter_first_action_phase`, `_advance` top, and the auction-close/phase bump). Test driven through `_Runner` (matches sweep policy, was red, now green: seeds 15/24/34/235); full 134-test suite green; euchre 1,000-game sweep: 1000/1000 finished, clean.
- **Last done:** M3 doc tooling landed (`babcd7c` pushed): `scripts/playtest_doc.py` renders docs/PLAYTEST.md from docs/PLAYTEST-raw.json (table + deduped findings + coverage gaps, 4 unit tests); `no-legal-move` findings now name the wedged phase index.
- **Next step:** full 34-ruleset × 1,000-game sweep RERUNNING in background (restarted 07:41Z with the euchre fix — the first run at 07:35Z had picked up stale pre-fix summary files; each ruleset's summary now regenerates from the fixed engine); on completion review findings/, write `docs/PLAYTEST.md`, run check.sh, commit/push M3.
- **Blocked on:** nothing.
- Pushed 504b495 (phase gating + .size()) + f7480a1 (import order) + c361f06/e1c0749/babcd7c (PLAYTEST.md renderer); CI green on dcf08a7; CI check pending for babcd7c.

## Needs the Maintainer

- Nothing yet.

## Log
- 2026-12-04: playtester hardening: score-phase detection covers params.award + free effects; `--all` glob fixed (rulesets/examples subdirs); EXCEPTION_IDS uses exact doc ids + oh-hell/bridge added; DEFAULT_BOUND 20k; 34-sweep clean except 8 documented exceptions.
- 2026-12-04: M2 done-when verified: sevens 100/100, cribbage 100/100 added to the suite's evidence (family-4 sweep complete).
- 2026-12-04: patience.turn (russian-bank/spite-and-malice): RB 100/100 finish via stop+multi-criteria ranking; SM legal-but-unfinishable (single tableau; SUPPORT.md); canFound arg order; foundation(s) builtin; multi-criteria ranking; 121 tests.
- 2026-12-04: solitaire.turn (klondike/freecell/spider) plays legally end to
  end: deal shapes verified, free-cell capacity, draw-3/recycle, spider run
  segments, face-up re-exposure; stuck phase ends, redeal resets the table
  (conservation bug fixed); naive policies do not finish (SUPPORT.md entry,
  spades precedent); decision 0005; parse cache; 117 tests.
- durak (beating.turn) plays end to end: take sweeps to hand, clear swaps
  roles, throw-ins attacker-only, trump card stays on the table, deal
  ends on first empty hand; 500/500 finish (2p) and 3–6p finish; 104 tests.
- 250be71 golf (draw.turn) plays end to end: swap keeps the layout full, knock
  ends the deal, 9-deal match scores and ranks; 95 tests green.

- 2026-12-03: sevens e2e via layout.turn (92 tests; 20-seed finish, conservation, replay); CI green on war/memory commit.
- 2026-12-03: beggar documented unfinishable in docs/SUPPORT.md + decision 0004 (5-card deal + 32 stock, only draws on match: 0/10 at 4p); proposed end.stall schema clause.
- 2026-12-03: war/concentration e2e via war.round + memory.turn (91 tests); war per-seat payments, A-high ranks, empty-hand tie resolution; 40-seed finish + 52-card conservation.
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
