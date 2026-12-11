# 0065 — Piquet's pique is expressible: the `scoreOrder` event-ordering primitive (decision 0013)

## Context

Piquet (catalogue 0013) was recorded as blocked on the order-dependent
repique/pique bonuses (decision 0051): a bonus conditioned on "reached 30
before the opponent scored anything" needs an event-ordering / sequence
primitive the DSL lacks — the expression language has no notion of the order
scoring events occurred in, only current state. The ROADMAP's M19 asks for
exactly that primitive and for Piquet with the declarations, repique, pique,
and capot.

## Finding

The repique is a state comparison (declarations are scored at a fixed point,
so "before the opponent scored" is `theirs == 0`). The **pique** is genuinely
order-dependent: 30 in declarations AND 30 in play, before the opponent
scored any play points — and play scoring happens trick by trick, so the
condition is about the sequence of events.

The primitive that covers it is a **per-deal event-ordering record**:

- A ruleset declares a top-level `scoreOrder` block mapping a kind to a
  seatDeal score var (Piquet: `{"play": "trickPoints"}`).
- After every move, the engine (`parlorlab/engine.py`,
  `_record_score_order`) records the tick (move counter) at which each seat's
  score for that kind first crossed zero, in `mech["score_order"]`.
- Two context functions (`parlorlab/context.py`) read the record:
  `scoredAt(seat, kind)` (the tick, or None) and `scoredBefore(seat, kind,
  other, kind2)` (strictly-before, an unrecorded score never before a
  recorded one).

The pique is then a real event-ordering condition:
`declTotal(s) >= 30 && deal.trickPoints[s] >= 30 &&
scoredBefore(s, 'play', opp, 'play')`.

## Decision

Build the `scoreOrder` primitive (engine recording + two context functions),
add the `scoreOrder` top-level property to the proposed schema
(`schema/proposed/0019-score-order.schema.json`), and ship Piquet with the
repique (state comparison) and the pique (event-ordering). Decision 0013's
blocker is surmounted.

## Consequences

- Piquet ships its full catalogue feature set: the comparative per-category
  declaration scoring (M16, decision 0056), the repique (+60), and the pique
  (+30) as a genuine event-ordering condition.
- The `scoreOrder` primitive is general: any game with an order-dependent
  scoring bonus can declare its score vars and read the recorded order.
- The capot (winning all tricks, +40) is part of the trick scoring already.
- Tests: `tests/test_score_order.py` (3). Playtest: see STATUS.md.