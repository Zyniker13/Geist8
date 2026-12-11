# 0027 — Thirty-One (Scat): the knock final round, the declare-31, and the life elimination

## What was built

Thirty-One (Scat, catalogue 0027) ships as
`proposed-rulesets/0027/thirty-one.ruleset.json` on three pieces:

- **The knock final round** (decision 0055, built earlier): `draw.turn`'s
  `knock.finalRound` option — a knock gives each other seat exactly one more
  draw-and-discard turn before the hand is revealed and scored.
- **The immediate declare-31** (`parlorlab/draw.py`, this milestone): a
  `declare` param on `draw.turn`. A seat whose hand value (the ruleset's
  `declare.value` def, defaulting to the plain card-value sum) reaches
  `declare.at` (31) is offered a `declare` move; declaring ends the deal
  (no final round) and records the declaring seat so the score phase pays
  every other seat a life. A seat that does not declare when it can loses
  the claim — the declare move is offered exactly at the threshold and is
  single-shot.
- **The life/penny elimination**: pennies are a `seatMatch` variable (each
  seat's lives, initial 3); the knock's lowest-hand-loses-a-life (the knocker
  sole lowest loses two) and the declare-31 (every other seat loses a life)
  are score-phase effects over `handValue(s)`; the match ends when at most
  one seat holds pennies.

## The hand value

Thirty-One's value is the best single suit: ace 11, court 10, else pip; three
of a suit sum all three, two of a suit sum those two (or use the odd card if
higher), three different suits the highest single card. The def expresses
this as `bestSuit(s)` = the max over the four suits of `suitSum(s, suit)`,
which for a three-card hand picks the highest single-suit sum — three of a
suit sums, and for two/three suits the max single-suit sum is the highest
card of that suit. The card value is a flat ternary chain (ace 11, court 10,
else `rankIndex + 1`).

## The knock scoring

The score phase reads `deal.knocked` / `deal.knockedSeat` (written by the
draw mechanic when the ruleset declares those deal vars — the mech flags are
not DSL-readable) and `deal.declared` / `deal.declaredSeat`. The knock branch
computes `lowest` and `tied` with `let` + folds, then pays: the knocker sole
lowest loses two, every other lowest loses one (a tie among non-knockers means
all of them lose; a tie involving the knocker means the others lose and the
knocker is safe unless sole lowest).

## Simplifications

- The pennies can go negative under uniform random play (no clamp drops a
  seat at 0 mid-hand); the match still terminates on "at most one seat holds
  pennies". The on-the-county / out-of-the-game elimination is the natural
  extension (clamp at 0 and skip a seat with 0 in the active set) but the
  reference interpreter records the negative-penny shape as a simplification.
- The stock-exhaustion continuation (play ends when a player declines to draw
  the top discard) is not separately modelled; the draw phase runs until a
  knock or declare.

## Verification

- `tests/test_declare.py`: 3 tests — the declare is offered only at 31,
  declaring ends the deal and records the seat, and the declare is
  single-shot.
- `tests/test_draw_final_round.py`: the knock final round (unchanged).
- `scripts/check_proposed.py`: OK.
- End-to-end probe: three seeds finish in ~10-13 deals with a winner.
- 1,000-game playtest: see STATUS.md.