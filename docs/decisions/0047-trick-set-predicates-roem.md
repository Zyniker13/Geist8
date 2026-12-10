# 0047 — Trick-level set predicates: `trick.hasRun` and `trick.hasFour` (Klaverjassen roem)

## Context

Klaverjassen (catalogue 0007) is blocked because **roem** — bonus points for
card combinations within a won trick (a run of three/four in a suit, four of a
kind, the king and queen of trump) — needs a predicate that inspects the *set*
of cards in a trick for a pattern. The DSL's trick model offered only
`trick.sum(c, f)` (an aggregate) and `trick.winner`, with no set-pattern
predicate (`inputs/docs/decisions/0007-klaverjassen-blocked-trick-combination-roem.md`).
The `run` concept in the DSL belongs to melding games (a sequence in a hand),
not a trick-level combination detector.

The ROADMAP's 2026-12-08 decision says to build the mechanics, not only
proposals, and a blocked game needs a real attempt. The roem is the M16
mechanic to build.

## Decision

Add two general trick-level set predicates to the trick view
(`parlorlab/context.py`, `_TrickView.call_method`):

- `trick.hasRun(order, suit, length)` — True when the trick's cards of `suit`
  contain `length` consecutive ranks under the ruleset's declared `order` (read
  positionally via `rank_index_for`, the same helper that honors a ruleset's own
  declared ranking). This is the roem run detector.
- `trick.hasFour(suit)` — True when four cards of `suit` are in the trick.

These read the cards as a SET, which the fold primitives (sum/filter/exists)
cannot express on their own. The roem order is a ruleset-declared `orders.roem`
list (low to high), so the predicates honor each game's own roem ladder.

Routing: `_method` in `parlorlab/expr.py` now sends a view's non-fold methods
to its `call_method` only when the view does not also fold (`as_items`), so
`trick.sum(c, ...)` keeps folding while `trick.hasRun(...)` reaches the set
predicates. Tests pin both paths (`tests/test_trick_set_predicates.py`).

## Consequences

- Klaverjassen's roem is now expressible: a ruleset declares `orders.roem` and
  scores the winning team with `trick.hasRun`/`trick.hasFour` in an `onTrickEnd`
  effect. The game can be built on the Piquet 32 deck with a suit auction and a
  roem-order strength def.
- The predicates are general (any order, any suit, any run length), so other
  combination-scoring trick games are unblocked the same way.
- check.sh green (224 tests, 27 proposed rulesets OK).