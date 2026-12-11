# 0051 — Piquet: the comparative per-category scoring IS expressible; the repique/pique ordering is the remaining blocker

## Context

Piquet (catalogue 0013) is recorded as blocked by two features
(`inputs/docs/decisions/0013-piquet-blocked-repique-pique.md`): the comparative
per-category declaration scoring (only the player with the best combination in
each category scores) and the order-dependent repique/pique bonuses. The ROADMAP
asks for a real attempt before a game stays blocked.

## Finding

The comparative per-category scoring is **expressible**, contrary to the earlier
record. The DSL exposes `hand(s)` (a seat's hand as a list) and the fold
primitives, and cross-hand comparisons evaluate in one expression:

```
hand(0).count(c, c.rank == 'A') > hand(1).count(c, c.rank == 'A')
```

evaluates correctly. So a declaration def can, per category (Point, Sequence,
Set, Carte Blanche), fold over each hand, compare the two, and award the
category to the better combination — with the face-value tiebreak and the
exact-tie-scores-nothing rule expressible as further comparisons. The
`meld.declare` mechanic's single-total model is not the only path; a
ruleset-side def can do the comparison.

The genuine remaining blocker is the **repique and pique**: a bonus conditioned
on a player reaching 30 in declarations (and, for the pique, in play) *before*
the opponent has scored anything. That needs an event-ordering / sequence
primitive the DSL does not have — the expression language has no notion of the
order scoring events occurred in, only current state. (A weak reading — "the
opponent's declaration total is 0 when you cross 30" — is a state comparison and
is expressible, but the repique's strict fixed category reckoning order and the
pique's actual-occurrence order are not reducible to current state without the
ordering primitive.)

## Decision

- The comparative per-category declaration scoring is recorded as expressible
  (a ruleset-side def comparing the two hands per category).
- The repique/pique order-dependent bonuses stay blocked: they need an
  event-ordering primitive the DSL lacks.
- Piquet is not built as a partial (the repique/pique are the catalogue's named
  feature); it stays under Needs the Maintainer until that primitive lands.

## Consequences

- The earlier "comparative scoring is not expressible" claim is corrected.
- A future Piquet build needs only the event-ordering primitive for the
  repique/pique; the deck, deal, discard, trick play, trick scoring, and the
  comparative declaration scoring are all expressible today.