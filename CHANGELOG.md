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

## v0.2.0 (unreleased — proposals awaiting maintainer review)

- M13 (patience profiles, 0038): 3 rulesets shipped (golf, forty-thieves,
  bakers-dozen); 7 blocked (source-unavailable profiles).
- M14 (tarot, 0015): no code change; two-phase play / Excuse / contracts /
  bouts remain blocked.
- M15 (Bid Euchre, 0022): proposal for a numeric-bid idiom (integer trick
  count + suit/no-trump); not implemented.
- M16+: proposals only (no rulesets built) for Klaverjassen roem (0007),
  Schieber Jass push (0008), Brisca mid-trick exchange and arrastre
  (0009), Escoba complement capture (0010), Piquet repique/pique (0013),
  Bezique meld reuse (0014), Écarté proposal exchange (0019), Pedro purge
  and replenish (0023), Preferans whist round (0024), Ninety-Nine premium
  round (0025) and adding (0026), Thirty-One knock and lives (0027),
  Chinchón run of seven (0031), Michigan three-part session (0037).

No 0.2.0 tag is pushed until the proposals are reviewed.
