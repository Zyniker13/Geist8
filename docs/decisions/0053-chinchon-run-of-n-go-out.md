# 0053 — The chinchón: a run-of-N go-out condition (Chinchón's run of seven)

## Context

Chinchón (catalogue 0031) is blocked by its catalogue-defining feature: a player
who makes a **run of 7 cards wins the game automatically** (the chinchón).
`inputs/docs/decisions/0031-chinchon-blocked-run-of-seven-auto-win.md` recorded
that the DSL's melding mechanic only supports fixed go-out conditions
(`wholeHandMelded`, `knock.maxDeadwood`) and the `end.when` expression cannot
inspect the structure of the melds (a run of length ≥ 7) — the same blocker class
as Klaverjassen's roem (decision 0007) and Escoba's complement capture
(decision 0010), both of which this lab has since unblocked with a general
primitive.

The ROADMAP's 2026-12-08 decision says to build the mechanics, not only
proposals. The melding mechanic (`parlorlab/melding.py`) already detects runs
(the `all_melds` run branch uses the `RANKS` ladder, aces low, no wrap), so a
chinchón is exactly a run of N in a suit within the seat's meld zone.

## Decision

Add a `goOut.when: "runOf"` condition to `melding.turn`
(`parlorlab/melding.py`, `_has_run`): a player whose meld zone holds `run`
consecutive same-suit ranks (the `RANKS` ladder, aces low, no wrap) goes out and
wins the deal. The run length is `goOut.run` (default 7, the chinchón). Tests pin
the run detection (`tests/test_chinchon.py`).

This mirrors the Klaverjassen roem fix (a general pattern predicate) and the
Escoba complement fix (a general capture mode): the catalogue-named feature is
expressed as a small, general primitive rather than a game-specific rule.

## Consequences

- Chinchón's run-of-seven is now expressible; the game can be built on the
  Spanish 40/48 deck with the rummy `melding.turn` mechanic, the draw-or-discard
  turn, the up card and stock, and the chinchón go-out.
- `_has_run` is general: any melding game whose win condition is a run of N can
  use it.
- check.sh green (233 tests, 30 proposed rulesets OK).