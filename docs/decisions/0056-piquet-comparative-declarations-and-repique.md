# 0056 — Piquet: comparative declaration scoring, the repique/pique, and a hand run-length primitive

## Context

Piquet (catalogue 0013) was recorded as blocked by two features
(`inputs/docs/decisions/0013-piquet-blocked-repique-pique.md`): the comparative
per-category declaration scoring (only the player with the best combination in
each category scores) and the order-dependent repique/pique bonuses. The ROADMAP's
2026-12-08 decision approves building the mechanics, and decision 0051 found the
comparative scoring is in fact expressible with `hand(s)` folds and cross-hand
comparisons.

The remaining gaps were: (1) the sequence category needs a run-length over a
hand, which the fold primitives cannot compute (no sort); (2) the discard is a
discard-and-replace from the talon, which `exchange.discardTo` (fixed count, no
replace) does not do; and (3) the repique/pique, which the decision framed as
needing an event-ordering primitive.

## Decision

- **`runLength(cards, order, suit)`** (`parlorlab/context.py`, `_run_length`):
  the longest run of consecutive ranks of `suit` among `cards` under the
  ruleset's declared `order` (read positionally via `rank_index_for`). The
  sequence declaration uses it; the fold primitives cannot order a hand's ranks.
- **`exchange.discardTo` `replaceFrom`** (`parlorlab/discards.py`): after
  discarding, draw the same number of cards back from a source zone (the talon),
  restoring the hand size. Piquet's discard-and-replace uses it with a fixed
  count (the talon has 8 cards, so 4 per player; the decision allows
  `exchange.discardTo`).
- **The repique/pique are state comparisons, not event-ordering.** Declarations
  happen at a fixed point (the `before` effects of the play phase), so "a player
  who scores 30 in declarations before the opponent has scored anything" is
  exactly `mine >= 30 && theirs == 0` — a current-state comparison the DSL
  already expresses. No event-ordering primitive is needed. The repique (+60)
  is awarded in the score phase on that condition.
- **The comparative per-category scoring** is a `before` effect on the play
  phase: for each category (Point, Sequence, Set, Carte Blanche) each seat's
  combination is compared with the opponent's, and only the better combination
  scores (with the face-value / highest-card tiebreaks and the exact-tie-scores-
  nothing rule).

## Consequences

- Piquet ships (`proposed-rulesets/0013/piquet.ruleset.json`): the 32-card
  Piquet pack, the 12-card deal with an 8-card talon, the discard-and-replace,
  the comparative declaration scoring, the no-trump trick play, and the
  repique/pique bonus. It plays a full game without error.
- `runLength` is general: any game whose declaration or win condition is a run
  length can use it.
- The earlier "the repique/pique need an event-ordering primitive" claim is
  corrected: for Piquet they are state comparisons, because declarations are
  scored at a fixed point.
- check.sh green (241 tests, 32 proposed rulesets OK).