# 0063 — Thirty-One's declare-31 and life elimination are expressible: draw.turn declare + deal-var writes (decision 0027)

## Context

Thirty-One (Scat, catalogue 0027) was recorded as blocked on three features:
the knock with a final round, the immediate declare-31 with a late-claim
penalty, and the per-seat life/penny elimination. The knock final round was
built earlier (decision 0055). This record covers the other two, per the
ROADMAP's "build rather than defer" correction.

## Finding

- **The immediate declare-31** is a player-initiated, mid-game, conditional
  deal-end gated on a hand-value threshold — expressible as a `declare` param
  on `draw.turn` (`parlorlab/draw.py`). A seat whose hand value (the ruleset's
  `declare.value` def) reaches `declare.at` is offered a `declare` move;
  declaring ends the deal (no final round) and records the declaring seat. The
  late-claim penalty falls out naturally: the declare move is offered exactly
  when the threshold is reached and is single-shot, so a seat that does not
  declare when it can simply never gets the move again (its 31 counts as 30 —
  it never claimed).
- **The life/penny elimination** is a `seatMatch` penny variable plus score
  effects: the knock's lowest-hand-loses-a-life (knocker sole lowest loses
  two) and the declare-31 (every other seat loses a life) are effects over
  `handValue(s)`, and the match ends when at most one seat holds pennies. The
  same shape as Ninety-Nine (Adding)'s penny economy (decision 0062).

Two supporting engine changes came with it:

- **The draw mechanic writes deal-scope vars** when the ruleset declares them
  (`_write_deal_var`): the knock/declare record `deal.knocked` /
  `deal.knockedSeat` / `deal.declared` / `deal.declaredSeat`, which the score
  phase reads. The mech flags alone are not DSL-readable, so a ruleset that
  needs to score on a knock or declare declares the deal vars and the draw
  mechanic fills them.
- **The declare's hand value** reads the draw mechanic's `layout(seat)` zone
  (not `hand(seat)`), so the default `declare.value` def sums
  `layout(seat).sum(c, cardValue(c))`.

## Decision

Build the `declare` param on `draw.turn`, ship
`proposed-rulesets/0027/thirty-one.ruleset.json` on it plus the knock final
round and the penny elimination, and record decision 0027's blockers as
surmounted. The knock, the declare-31, and the life elimination are all
expressible.

## Consequences

- Thirty-One plays end-to-end: deal, draw-and-discard, the knock final round,
  the declare-31, and the life/penny elimination match.
- The `declare` param is general: any draw-and-discard game with an
  immediate-claim threshold can use it.
- The pennies can go negative under uniform random play (no mid-hand clamp);
  the match still terminates on "at most one seat holds pennies". Recorded as
  a simplification in the notes.
- Tests: `tests/test_declare.py` (3). Playtest: see STATUS.md.