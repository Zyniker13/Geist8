# 0048 — The auction `nextTurn` route: a two-seat push (Schieber Jass)

## Context

Schieber Jass (catalogue 0008) is blocked by the **push** (*schieben*): after
the deal, forehand proposes a contract and forehand's **partner** (the seat two
places away) must choose the final contract. The two partners negotiate between
themselves; the opponents never bid. `inputs/docs/decisions/0008-schieber-jass-blocked-two-seat-push.md`
recorded that the DSL's auction is a turn-order cycle over all seats advancing
`(seat + 1) % num_seats` — strictly adjacent — with no way to restrict a round
to two specific seats or make the partner (a non-adjacent seat) the second
bidder.

The ROADMAP's 2026-12-08 correction says to check `rotateTo` (Schieber's push)
before writing new schema. `rotateTo` names a round's opening seat and
`skipWhen` excuses a seat, but neither can make the turn JUMP to the partner
after forehand proposes, and neither ends the round after two calls.

## Decision

Add a `nextTurn` expression to an `auction.rounds` call
(`parlorlab/auction.py`):

- a call may carry `nextTurn`, an expression evaluated with the acting seat
  bound; when present it overrides the adjacent advance and routes the turn to
  the named seat. The push's propose call sets `nextTurn: "(seat + 2) %
  seats().count()"` so the turn goes to the partner.
- the round's `endWhen` closes the auction once the partner has finalized. The
  `endWhen` check now rebuilds its context AFTER the call's sets (the same
  staleness class the M6 score-phase fix and the anytime `closes`/`after`
  re-read addressed), so a finalize that sets `deal.finalized` is visible to
  the `endWhen` that closes the round.

Together these express the push: forehand proposes (routing the turn to the
partner), the partner finalizes (setting a var the `endWhen` sees), and the
opponents never act. Tests pin the routing and the close
(`tests/test_next_turn.py`).

## Consequences

- Schieber Jass's push is now expressible; the game can be built on the French
  36 deck with the push auction, the non-natural trump rank (Under > 9 > Ace >
  King > Ober > Banner via a `strength` def), the Jass trumping rule, and the
  single/double/treble/quadruple multiplier.
- `nextTurn` is general: any auction whose turn must jump to a non-adjacent
  seat (a partner, a named player) can route it, and `endWhen` now sees the
  values a call writes.
- check.sh green (226 tests, 28 proposed rulesets OK).