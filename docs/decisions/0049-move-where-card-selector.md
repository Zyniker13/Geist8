# 0049 — The move effect's `where(c, expr)` card selector (a Brisca step)

## Context

Brisca (catalogue 0009) is blocked by two mid-trick, out-of-turn, conditional
actions: the **seven exchange** (a player holding the 7 of trump and a won
trick may swap it for the turned-up trump card, at any time, even mid-trick)
and the **arrastre** (a call when leading the ace of trump that forces the
other players to play their best trump). `inputs/docs/decisions/0009-brisca-blocked-mid-trick-exchange-arrastre.md`
recorded that the DSL's exchange mechanics are discrete pre-trick phases and
its trick-play predicates are static.

The ROADMAP's 2026-12-08 decision says to build the mechanics, not only
proposals, and a blocked game needs a real attempt (code and tests that show
exactly which rule fails). The first concrete gap is that the `move` effect's
card selector (`_selected_cards` in `parlorlab/effects.py`) supports only
`all`, `top(n)`, and `playedBy(seat)` — it cannot name a specific card by
rank/suit, which the seven exchange needs (move the 7 of trump out of a hand).

## Decision

Add a `where(c, expr)` card selector to the `move` effect
(`parlorlab/effects.py`, `_selected_where`): it selects the cards of the source
zone matching a predicate, with the binder `c` exposing `c.rank` / `c.suit` /
`c.id` like the fold primitives do. This is a small, general primitive — any
move that targets a specific card by a condition (an exchange, a discard of a
named rank) can use it. Tests pin it (`tests/test_where_selector.py`).

## Consequences

- The seven exchange's card-swap half is now expressible as a `move` with
  `cards: "where(c, ...)"`. The remaining Brisca blockers are the mid-trick,
  out-of-turn TIMING (the swap happens during a trick, not on the acting
  seat's turn) and the arrastre's forced-play call — both need a trick-play
  out-of-turn action mechanism the DSL does not yet have. Those stay recorded
  under Needs the Maintainer until that mechanism lands.
- `where(c, expr)` is general and unblocks any ruleset that moves a card by a
  condition, not just Brisca.
- check.sh green (230 tests, 29 proposed rulesets OK).