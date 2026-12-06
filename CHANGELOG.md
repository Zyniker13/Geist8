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
