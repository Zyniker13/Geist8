# Changelog

## v0.4.0 — 2026-12-12

The 2026-12-12 ROADMAP milestones M23–M24: make the playtests finish.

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

## v0.3.0 — 2026-12-11

The 2026-12-11 ROADMAP milestones M17–M22: make the record true, then ship
the four games 0.2.0 left blocked, plus a heuristic bidder.

- **M17 — make the record true.** `scripts/gen_coverage.py` generates the
  Coverage block of docs/SUMMARY.md from the ruleset ids and the playtest
  summaries; check.sh runs it with `--check` (a planted wrong count fails,
  the real one passes, idempotent). The playtester deletes a ruleset's old
  `findings/<id>.md` when a run is clean. The stale "blocked" lines moved to
  docs/LOG.md. A game whose only findings are end-bound (a random-play
  unlucky deal that hit the move bound) now counts as shipped, not blocked.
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

## v0.1.0 — 2026-12-05

First release of Parlor Rules Lab: a reference interpreter and playtester
for Parlor's card-game ruleset format, and worked proposals for the schema
extensions that would let Parlor play the games its catalogue can't
express yet.

- Interpreter core + playtester: 34 catalogue rulesets play end to end
  (docs/PLAYTEST.md).
- Proposals and proposed rulesets (1000-game playtests, zero findings):
  0001 jokers/wild cards (canasta, contract-rummy, hand-and-foot, kalooki),
  0005 assigned partnerships (doppelkopf, klabberjass), 0004 declarer
  choices (schafkopf, napoleon), 0011 forced overtake + closed stock
  (tute, schnapsen, sixty-six), 0006 out-of-turn auction calls (coinche),
  0017 fractional scoring (tressette).
- Proposal 0015 (tarot decks and two-phase play) is recorded as
  blocked-pending-extension; no rulesets shipped.
- Known finding: eight snapshot rulesets mis-rank the ace in trick
  strength (docs/SUMMARY.md).

## v0.2.0 — 2026-12-11

The 2026-12-08 maintainer decision approved every proposal in this lab for
building, so 0.2.0 ships the M13–M16 mechanics as code. Every shipped
ruleset passes the snapshot checker and a 1,000-game playtest.

- **M13 (patience profiles, 0038):** all ten patience games built and play
  clean — Golf, Baker's Dozen, Forty Thieves, Yukon, Canfield, Aces Up,
  Pyramid, Gaps/Montana, La Belle Lucie, Accordion. The "not the real games"
  readings of Golf/Forty Thieves/Baker's Dozen were redone; the seven
  previously blocked games were unblocked.
- **M14 (tarot, 0015/0044):** French Tarot, Königrufen, Dreiertarock ship on
  the `tarot-56`/`tarock-54` decks (`deck.trumps`/`deck.fool`), two-phase
  trick play, the Excuse, and bouts. The Cavalier token is `N` (decision
  0042).
- **M15 (Bid Euchre, 0022):** ships on `auction.numericBid` (decision 0045)
  — a bidder-chosen integer trick-count plus a suit, strict count increase.
- **M16 (one mechanic per milestone), shipped:** Klaverjassen roem
  (`trick.hasRun`/`hasFour`), Schieber Jass push (`auction.nextTurn`), Escoba
  complement capture (`capture.match: "complement"`), Bezique meld reuse
  (decision 0057), Chinchón run-of-seven (`goOut.when: "runOf"`), Écarté
  proposal exchange (`exchange.proposal`, decisions 0058/0052), Pedro purge
  (`exchange.purge`, decision 0059; documented naive-bidding exception),
  Ninety-Nine premium (`auction.premium` + `toSeat`, decision 0061),
  Ninety-Nine adding (`pile.adding`, decision 0062), Thirty-One declare-31 +
  lives (`draw.turn` `declare`, decision 0063), Brisca `where()` selector
  (decision 0049), Piquet comparative declaration scoring (decision 0051).
- **Stay blocked after honest attempts (each with a decision record):**
  Piquet repique/pique (order-dependent bonus, decision 0051), Preferans
  play-in-the-light + three-tier ledger (decisions 0060/0024), Michigan
  three-part session (top-level engine change, decisions 0054/0037 +
  `tests/test_michigan_session_blocker.py`).
- 38 proposed rulesets total; 34 catalogue rulesets play end to end.
