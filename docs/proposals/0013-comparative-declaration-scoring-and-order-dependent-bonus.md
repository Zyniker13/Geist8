# 0013 — Comparative per-category declaration scoring and order-dependent bonuses (Piquet)

**Status:** proposal for M16. Targets the blocker recorded in
`inputs/docs/decisions/0013-piquet-blocked-repique-pique.md`
(Piquet blocked: comparative per-category declaration scoring and the
order-dependent repique/pique bonuses are not expressible).

## Problem

Piquet scores declarations **per category**, where **only the player with
the best combination in each category scores** for that category, with
face-value tiebreaks and an exact-tie-scores-nothing rule. Categories:
Point (most cards in one suit), Sequence (longest run), Set (quatorze 14 /
trio 3), Carte Blanche (20).

Additionally, two **order-dependent bonuses**:

- **Repique** — score 30 in declarations only, before the opponent scores
  anything for declarations, +60. Categories are reckoned in a strict
  fixed order (Carte Blanche, Point, Sequences, Quatorzes/trios, Points
  made in play).
- **Pique** — score 30 in declarations and play before the opponent scores
  anything, +30. Scores counted in order of occurrence.

The DSL's `meld.declare` computes the declarer's own meld sum, not a
comparative per-category scoring. The expression language has no
ordering-of-events primitive, so an order-dependent bonus is not expressible.

## The idiom

Two new mechanics:

- **`declaration.compare`** — a score phase that compares two hands
  per category, awards each category to the better combination, and
  applies face-value tiebreaks and the exact-tie-scores-nothing rule.
  Categories: Point, Sequence, Set, Carte Blanche.
- **`score.orderBonus`** — a bonus conditioned on the sequence of scoring
  events (e.g. "reached 30 before the opponent scored anything"), with
  an optional fixed category reckoning order.

## What is and is not unblocked

- **Unblocked:** Piquet via both features. Its expressible core (Piquet 32
  deck, 12-card deal, discard-and-replace-from-talon, plain trick, trick
  scoring cards 10 / capot 40 / last trick +1) already works.
- **Not unblocked:** other games whose defining features are comparative
  per-category scoring or order-dependent bonuses — they are blocked by
  the same idiom.

## Alternatives considered

- **Reuse `meld.declare`.** Rejected: it computes the declarer's own meld
  sum, not a per-category comparison.
- **Score phase arithmetic.** Rejected: comparison is a two-hand operation
  over categories, not a single-hand sum.
- **A single `meld.declare` with per-category params.** Rejected: the
  idiom would have to be duplicated per game; a shared comparative
  mechanic is the reusable shape.

## Consequences

- Needs a schema delta and an engine change in the scoring path. No
  rulesets land until it is accepted.
- Distinct from `auction.numericBid` (M15); no cascading dependency.
- Do not tag v0.2.0 over this proposal — it is for maintainer review.
