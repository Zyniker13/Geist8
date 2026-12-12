# Parlor Rules Lab — Summary (v0.4.0)

Parlor Rules Lab is a reference interpreter and playtester for Parlor's
card-game ruleset format, plus worked proposals for the schema extensions
that would let Parlor play the games its catalogue can't express yet.
The interpreter plays the catalogue's rulesets (and the proposed ones)
with seeded random players; the playtester finds faults in the catalogue's
rulesets and in each proposal.

## Proposal results

### 0001 — Jokers and wild cards (M4)
Unblocks decisions 0021, 0028, 0029, 0030 (Five Hundred, Hand and Foot,
Contract Rummy, Kalooki) and — partially, pending the kitty/auction half —
0042 (Bid Whist) and 0043 (Canasta).
Schema change (two new optional `deckSpec` properties): `deck.jokers`
(distinct joker cards added to the pack) and `deck.wilds` (ordinary cards
that act as wilds when melded), plus a `wildsWorth` param on melding.
Interpreter support: wild-aware melding, jokers in deck/rank/expr/strength
handling, `wildsWorth` scoring.
Rulesets (1000-game playtests, zero findings): canasta, contract-rummy,
hand-and-foot, kalooki.

### 0005 — Card-based partnerships (M5)
Unblocks decisions 0005 and 0018 (Sheepshead, Doppelkopf, Klabberjass).
Schema change: one new value for the `players.teams` string
(`"assigned"`) and three context functions (`team()`, `partner()`,
`opponents()`) that consult a per-seat team table. No other schema delta.
Interpreter support: assigned-mode team resolution in `_team_of_seat` and
team/partner/opponents functions.
Rulesets (1000-game playtests, zero findings): doppelkopf, klabberjass.

### 0004 — Declarer choices after the bid (M6)
Unblocks decision 0004 (Bavarian Schafkopf).
Schema change: two new optional params on an `auction.rounds` round —
`rotateTo` (the round rotates to a different seat/dealer) and `skipWhen`
(a round is skipped unless the condition holds), plus per-call `after`.
Interpreter support: round-level rotation/skip, before-effects, deal-var
reset, eval-context refresh.
Rulesets (1000-game playtests, zero findings): schafkopf, napoleon (0020,
same blocker class via the fixed-ladder idiom).

### 0011 — Forced overtake and closing the stock (M7)
Unblocks decision 0011 (Tute) and decision 0016 (Schnapsen, Sixty-Six).
Schema change: `follow.mode` (`overtake` / `beatLed`) and `closeStock` /
`activate` actions; no base-schema delta.
Interpreter support: dynamic forced-overtake legality, closeStock and
activate actions, draw-after-trick-when.
Rulesets (1000-game playtests, zero findings): tute, schnapsen, sixty-six.

### 0006 — Out-of-turn auction calls (M8)
Unblocks decision 0006 (Coinche) and the out-of-turn half of 0018
(Klabberjass Kontra/Re/Schenken — in scope of the mechanic but not part of
the landed ruleset).
Schema change: one optional `anyTime` block on `auction.rounds` — calls
offered to any seat while the auction is open, gated by `allowed`, with
per-call `after` and a single-shot `anytime_spent` guard.
Interpreter support: `_anytime_moves` / `_apply_anytime_call` in
`parlorlab/auction.py`.
Rulesets (1000-game playtests, zero findings): coinche.

### 0017 — Fractional scoring (M10)
Unblocks decision 0017 (Tressette).
Schema change: none — integer thirds + floor division (`/`) in the DSL do
the arithmetic (the blocked record's "no division" claim was stale).
Rulesets (1000-game playtests, zero findings): tressette.

### 0015 — Tarot decks and two-phase play (M9)
Unblocks decisions 0015 and 0044 (Königrufen, French Tarot, Dreiertarock).
Schema change: `deck.trumps` (Trump1..TrumpN) + `deck.fool` (Fool) proposed
(`schema/proposed/0015-tarot-decks-and-two-phase-play.schema.json`) and
supported by the interpreter (deck materialises trumps/Fool; trump and Fool
cards have effective suit "trump" and natural strength Trump1..N, Fool = 0).
Two-phase trick play, Excuse penalty-shift and bouts are not shipped — the
games stay blocked pending those mechanics. No rulesets landed.

## Known findings
`findings/catalogue-strength-defs-assume-ace-high.json` — eight Geist3
snapshot rulesets mis-rank the ace in trick strength (bare `rankIndex`
under an A-high game). Fixed only on the Geist8 side; `inputs/` untouched.

## 0.2.0 — shipped (the 2026-12-08 maintainer decision approved every proposal)

The 2026-12-08 maintainer decision approved every proposal in this lab for
building, so 0.2.0 ships the M13–M16 mechanics as code, not just proposals.
Every shipped ruleset passes the snapshot checker and a 1,000-game playtest.

### M13 — Patience profiles (0038)
All ten patience games built and play clean: Golf, Baker's Dozen, Forty
Thieves, Yukon, Canfield, Aces Up, Pyramid, Gaps/Montana, La Belle Lucie,
Accordion. The 2026-12-08 correction's "not the real games" readings of
Golf/Forty Thieves/Baker's Dozen were redone; the seven previously blocked
games were unblocked. See `docs/notes/0038-*.md` and decision 0038.

### M14 — Tarot completion (0015, 0044)
French Tarot, Königrufen, Dreiertarock ship on the `tarot-56` / `tarock-54`
decks (`deck.trumps`/`deck.fool`), two-phase trick play, the Excuse, and
bouts. The Cavalier token is `N` per the 2026-12-10 maintainer decision
(decision 0042).

### M15 — Numeric bids (0022)
Bid Euchre ships on `auction.numericBid` (decision 0045): a bidder-chosen
integer trick-count plus a suit, strict count increase.

### M16 — one mechanic per milestone
Shipped (each 1,000-game playtest clean unless noted):
- **0007 Klaverjassen** — `trick.hasRun`/`trick.hasFour` set predicates (roem).
- **0008 Schieber Jass** — the two-seat push (`auction.nextTurn`).
- **0010 Escoba** — `capture.match: "complement"` (capture-to-15).
- **0014 Bezique** — the per-card meld-reuse ledger + forced win (decision 0057).
- **0031 Chinchón** — `goOut.when: "runOf"` (run-of-seven go-out).
- **0019 Écarté** — `exchange.proposal` (the propose/buy/reject loop) +
  Stichzwang via `follow.mode: "overtake"` (decisions 0058, 0052).
- **0023 Pedro/Cinch** — `exchange.purge` + the ladder's level/strain stores
  (decision 0059); ships as a documented naive-bidding exception (SUPPORT.md).
- **0025 Ninety-Nine (Trick Game)** — `auction.premium` (two-tier
  declare/reveal) + `exchange.discardTo` `toSeat` (decision 0061).
- **0026 Ninety-Nine (Adding)** — `pile.adding` (non-monotonic running total,
  direction reversal, penny elimination; decision 0062).
- **0027 Thirty-One** — `draw.turn` `declare` (declare-31) + the life/penny
  elimination (decision 0063).
- **0009 Brisca** — the `where(c, expr)` card selector (decision 0049); the
  mid-trick timing and arrastre stay blocked.
- **0013 Piquet** — comparative declaration scoring is expressible; the
  order-dependent repique/pique stays blocked (decision 0051).

Stay blocked after honest attempts (each with a decision record):
- **0024 Preferans** — play-in-the-light (one seat plays two hands; the
  `dummy` spec controls one seat) and the three-tier whist/pool/dump ledger
  (per-trick inter-seat payments). Decision 0060. *(Superseded in 0.3.0 —
  Preferans ships; see below.)*
- **0037 Michigan / Tripoli** — the three-part session wrapper (a top-level
  engine change: loader branch + session game loop + schema delta). Decisions
  0054 and the blocker test `tests/test_michigan_session_blocker.py`.
  *(Superseded in 0.3.0 — Michigan ships; see below.)*

## 0.3.0 — shipped (the 2026-12-11 ROADMAP milestones M17–M22)

0.3.0 makes the record true and ships the four games 0.2.0 left blocked,
plus a heuristic bidder:

- **M17 — make the record true.** `scripts/gen_coverage.py` generates the
  Coverage block of docs/SUMMARY.md from the ruleset ids and the playtest
  summaries; check.sh runs it with `--check` (a planted wrong count fails,
  the real one passes, idempotent). The playtester deletes a ruleset's old
  `findings/<id>.md` when a run is clean. The stale "blocked" lines moved to
  docs/LOG.md.
- **M18 — Brisca (0009).** The trick-play `midTrick` block: the seven-of-
  trumps exchange (`midTrick.exchange`, an out-of-turn card swap offered to
  any seat whose `allowed` holds mid-trick, using the `where()` selector) and
  the arrastre (`midTrick.force`, a leader's call forcing the remaining seats
  to play their best trump). Playtest 1000/1000 clean. Decision 0064.
- **M19 — Piquet (0013).** The `scoreOrder` event-ordering primitive: a
  ruleset declares `scoreOrder`, the engine records the tick each seat's
  score first crosses zero, and `scoredAt`/`scoredBefore` read the recorded
  order — the pique (+30) is a genuine event-ordering condition. Playtest
  1000/1000 clean. Decision 0065.
- **M20 — Preferans (0024).** Ships on all four decision-0024 primitives:
  play-in-the-light (the `dummy` spec's `seats` list), the whist round (a
  second auction round with `rotateTo` + `skipWhen` — no new primitive,
  decision 0066), the talon exchange, and the three-tier whist/pool/dump
  ledger. Playtest 0/1000 (documented exception — the naive-bidding class;
  with the target at 100 the game finishes in 2-5 deals, mechanics
  rule-exact). Decision 0066.
- **M21 — Michigan / Tripoli (0037).** Ships on the session wrapper
  (`parlor.session/1` composes N child rulesets; each runs to its own end,
  its scores bank into the running total, the combine rank resolves the
  winner) and the new `stops.play` mechanic (the matching stage). The blocker
  test is a passing test. Playtest 978/1000 finished. Decision 0067.
- **M22 — heuristic bidder.** `parlorlab/heuristic.py` is a seeded,
  deterministic bidding policy wired as a `--heuristic` playtest option.
  Measured finding: the bid is not the bottleneck — the random PLAY bounds
  the finish rate, so the 950/1000 target is not reachable by a bid heuristic
  alone; the three games stay documented exceptions, recorded honestly.
  Decision 0068.

## 0.4.0 — shipped (the 2026-12-12 ROADMAP milestones M23–M24)

0.4.0 makes the playtests finish: it fixes the one genuine infinite loop and
adds a heuristic play policy so the contract games can show a match ending.

- **M23 — Michigan's end bound.** Seed 3's 20,000-move end bound was a
  genuine infinite loop, not a too-low bound: a same-suit endgame where every
  seat's whole hand is the suit just played, so every lead is excluded and
  every seat passes forever. `parlorlab/stops.py` `stops_done` now also ends
  the play when no seat can lead a different suit (MICH-3.3 — the cards go to
  the kitty), not only when a hand empties. A regression test covers the wedge
  and the continue case. **Michigan 1000/1000 finished, clean** (was 978).
- **M24 — a heuristic play policy for contract games.** `heuristic_play`
  (the declarer's side plays the lowest card that wins the trick so far when
  it needs tricks, else the lowest; a controlled/dummy move's contract check
  reads the exposed seat) + the bid policy underbids + a deterministic whist
  decision, wired as `--heuristic`. **Measured (1,000-game runs): Oh Hell
  982/1000 clean (clears 950), Pedro 847/1000 clean (short of 950), Contract
  Bridge 0/200, Preferans 0/200.** Decision 0069 records the exact rules that
  stop Bridge (BRG-2.2's sparse [1,7] ladder climbs to 7NT) and Preferans
  (PF-4.1's solo contract under `teams: none`, set by random defence); one
  global bid-ceiling guard cannot serve all four. SUPPORT.md updated: Oh Hell
  resolved, Pedro recorded, Bridge/Preferans stay exceptions.

## Coverage
<!-- coverage:begin (generated by scripts/gen_coverage.py) -->
- 31 catalogue rulesets play end to end (docs/PLAYTEST.md).
- 41 proposed rulesets:
  - 35 ship clean (1,000-game playtests, zero findings):
    - accordion.standard
    - aces-up.standard
    - bezique.standard
    - bid-euchre.standard
    - brisca.standard
    - canasta.proposed
    - chinchon.standard
    - coinche.proposed
    - contract-rummy.proposed
    - doppelkopf.proposed
    - dreiertarock.standard
    - ecarte.proposed
    - escoba.standard
    - french-tarot.standard
    - gaps.standard
    - golf.patience
    - hand-and-foot.proposed
    - kalooki.proposed
    - klabberjass.proposed
    - klaverjassen.standard
    - koenigrufen.standard
    - la-belle-lucie.standard
    - michigan.standard
    - napoleon.proposed
    - ninety-nine.adding
    - ninety-nine.trickgame
    - piquet.standard
    - pyramid.standard
    - schafkopf.proposed
    - schieber-jass.standard
    - schnapsen.proposed
    - sixty-six.proposed
    - thirty-one.scat
    - tressette.proposed
    - tute.proposed
  - 6 are documented naive-play exceptions (docs/SUPPORT.md):
    - bakers-dozen.standard
    - canfield.standard
    - forty-thieves.standard
    - pedro.proposed
    - preferans.standard
    - yukon.standard
- Blocked records after honest attempts carry a decision record under docs/decisions/ (Piquet repique 0051, Preferans light play + ledger 0060, Michigan three-part session 0054).
<!-- coverage:end -->

## Known findings
`findings/catalogue-strength-defs-assume-ace-high.json` — eight Geist3
snapshot rulesets mis-rank the ace in trick strength (bare `rankIndex`
under an A-high game). Fixed only on the Geist8 side; `inputs/` untouched.
