# 0055 — The knock's final round: `draw.turn` `knock.finalRound` (Thirty-One)

## Context

Thirty-One / Scat (catalogue 0027) is blocked in part by its **knock**: a player
may, at the start of their turn, knock — which ends the deal but, unlike golf's
knock, **gives each other player one final draw-and-discard turn** before the
hand is revealed and scored (`inputs/docs/decisions/0027-thirty-one-scat-blocked-knock-lives.md`).
The DSL's `draw.turn` mechanic supports a `knock` param, but it ends the deal
immediately (`endsDeal: true`); there was no "one more turn each" final round.

The ROADMAP's 2026-12-08 decision says to build the mechanics, not only
proposals. The final round is a bounded extension of the existing knock, not a
new mechanic class.

## Decision

Add a `knock.finalRound` option to `draw.turn` (`parlorlab/draw.py`):

- with `knock.finalRound` true, a knock opens a **final round**: the turn
  advances past the knocker and each of the other `num_seats - 1` seats takes
  exactly one more draw-and-discard turn (and may not knock again) before the
  phase ends;
- without it (golf), the knock ends the deal immediately, exactly as before.

The final-round state is tracked in `mech` (`draw_in_final`,
`draw_final_remaining`, `draw_final_done`); `draw_done` reports done only once
the final round is exhausted, and `draw_moves` suppresses the knock move during
the final round. Tests pin the count (`tests/test_draw_final_round.py`).

## Consequences

- Thirty-One's knock (with its final round) is now expressible; the game can be
  built on the French 52 with the `draw.turn` mechanic, the hand-value def, and
  the lowest-hand-loses scoring.
- The remaining Thirty-One blockers (the immediate declare-31 with a late-claim
  penalty, and the per-seat life/penny elimination) stay recorded under Needs
  the Maintainer — they need a mid-game conditional deal-end and a per-seat
  elimination model the DSL does not have.
- check.sh green (239 tests, 31 proposed rulesets OK); golf's knock is unchanged.