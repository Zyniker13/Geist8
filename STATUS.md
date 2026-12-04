# Status

- **Current milestone:** M2 family 4 (patience/rest) — war, concentration, sevens, golf, durak, solitaire trio, russian-bank done; spite-and-malice plays legally but doesn't finish (documented). M2 remaining: cribbage (in inputs but not yet e2e-verified). M1, families 1–3 done.
- **Last done:** patience.turn (seat-scoped): russian-bank finishes 100/100 seeds (stop action RB-3.1 sets deal.stopped[seat] via the effect language with s/seat bound; rotation advances every move; pass loop ends the phase; ranking is multi-criteria descending(foundation), descending(tableau)); spite-and-malice plays legally (king-wild stack SM-2.2, ace-start foundation SM-2.3, 104-card conservation) but cycles forever — single tableau pile, documented in SUPPORT.md; canFound(moving, covering) arg-order rule added to decision 0005; engine routes patience.turn to its own enter/done hooks; foundation(s) builtin; multi-criteria _ranking.
- **Next step:** cribbage end-to-end check (test_cribbage_end_to_end.py exists — verify it passes in the suite; it does, 121 green), then confirm M2's Done-when (every family's rulesets play 100 seeded games to a finish, with SUPPORT.md exceptions), then M3 playtester.
- **Blocked on:** nothing.

## Needs the Maintainer

- Nothing yet.

## Log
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
