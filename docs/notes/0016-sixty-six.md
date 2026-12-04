# Sixty-Six (Schnapsen's 24-card elder sibling) — design notes

Source: Pagat, "Sixty-Six" (https://www.pagat.com/marriage/schn66.html).

## What it is

Two-player point-trick game, 24-card pack (A K Q J 10 9), five cards each,
one turned for trump with a nine-card talon (identical deal shape to the
Schnapsen form already shipped under `proposed-rulesets/0016/`). Card
values: A=11, 10=10, K=4, Q=3, J=2, and the nine is worthless in tricks
but is the exchange card. Winner of the trick leads next and draws first.

## Relation to the shipped Schnapsen form

The v1 form of 0016 plays deals out to the last trick, scores at deal end,
and leaves marriages and the trump-Jack exchange to a later form (SCH-4.2).
Sixty-Six v1 here follows the same scope: no marriages, no going-out
claim, no trump-nine exchange yet — the deal-out-to-the-last-trick form.
Differences that survive the narrowing:

- **Pack**: 24 cards (nine retained) instead of 20.
- **Talon**: 24 − 10 dealt − 1 turn-up = 13 cards (Schnapsen: 9).
- **Closing**: the leader may close the talon from the second trick on
  (same as Schnapsen) — once closed, no draws and strict following.
- **Show/claim**: to score at all a player must have 66 card points AND
  have taken at least one trick; the claim itself is out of v1 scope, so
  scoring happens at deal end exactly as in the shipped form.
- **Scoring tiers** (at deal end, claimant has ≥66 and ≥1 trick):
  opponent took no trick → 3; opponent has <33 → 2; otherwise → 1.
  If nobody reaches 66 by the last trick, the winner of the last trick
  scores 1 game point.

## Engine mapping

- Deal, trick-play, closeStock, drawAfterTrick, onStockEmpty: identical
  structure to `schnapsen.ruleset.json`; only the remove list changes
  (nines stay) and the talon size follows automatically.
- Strength: rank chain J<Q<K<9<10<A for tricks (decision 0012: never
  read `orders.natural` positionally). Note the NINE sits between K and
  10 in trick strength but scores 0 points — `cardValue` maps it to 0.
- Score phase: same `filter/max` winner-selection as Schnapsen, with the
  66/33 tiers plus the last-trick fallback.

## Simplifications (v1, same class as SCH-4.2)

- No marriages (K+Q of trump declared while holding the lead).
- No trump-nine exchange (swap the nine for the turn-up while holding it).
- No in-play go-out claim; scoring only at deal end.

These are the same exclusions proposal 0011 records for Tute and the
shipped Schnapsen form records as SCH-4.2; they are engine-independent
(rule coverage, not schema) and are candidates for a later form.
