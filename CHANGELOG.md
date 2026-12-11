# Changelog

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
