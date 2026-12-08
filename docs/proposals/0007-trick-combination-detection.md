# 0007 — Trick-level combination detection for roem (Klaverjassen)

**Status:** proposal for M16. Targets the blocker recorded in
`inputs/docs/decisions/0007-klaverjassen-blocked-trick-combination-roem.md`
(Klaverjassen blocked: roem needs trick-level combination detection).

## Problem

Klaverjassen (Amsterdam/Rotterdam) scores bonus points for combinations
within a **won trick**: a run of three of a suit (20), a run of four (50),
a run of three or four including king+queen of trump (40 / 70), four
kings/queens/aces/tens (100), four jacks (200), and the king+queen of
trump (stuk, 20), plus 10 for the last trick and 100 for taking all
tricks (pit).

The DSL's trick model offers only `trick.sum(card, fn)` (an aggregate) and
`trick.winner`. There is no predicate that inspects the **set** of cards
in a trick for a pattern — "these cards form a run of three in a suit,"
"these cards are four of a kind," "these cards include the king and queen
of trump." The `run` concept in the DSL is meld-side (a sequence in a
player's hand); it is not a trick-level combination detector and cannot
be pointed at the cards of a won trick.

## The idiom

A proposed `trick.hasRun` / `trick.hasFourOfKind` style predicate set,
used by phase scoring phases on the trick the engine just finished:

- `trick.hasRun(suit, length)` — true iff the trick's cards contain a run
  of `length` cards in `suit`, in the game's roem order (accepted as a
  game-level def: ordinal over (rank, suit)).
- `trick.hasFourOfKind()` — true iff the trick contains four identical
  ranks.
- `trick.hasTrumpKQ()` — true iff the trick contains the trump king and
  queen.

These are context expressions evaluated in the score phase (after
`trick.winner` is fixed), the same shape as `trick.sum`.

## What is and is not unblocked

- **Unblocked:** Klaverjassen via roem (the catalogue-defining feature).
  Its other expressible features (trump auction with all-pass, non-natural
  trump rank) already work today via `auction.ladder` and a `strength(c)`
  def.
- **Not unblocked:** Kraken / Wilde Boom variation (hand-claimed roem,
  kraak doubling) — a different profile, out of scope here.
- **Not unblocked:** any other game that needs the same predicate would
  be unblocked by the same idiom (a general-purpose trick-pattern test).

## Alternatives considered

- **`trick.sum` + arithmetic.** Rejected: aggregation cannot detect
  patterns; a run is a constraint over *which* cards are present, not an
  additive quantity.
- **Card-level `playAllowed`/`leadAllowed` predicates.** Rejected: these
  guard who may play, not what the won trick contains.
- **Per-game DSL idiom (manual `def` over `remaining`).** Rejected: the
  trick is closed by the time roem is scored; `remaining` no longer holds
  the trick's cards.

## Consequences

- Needs a schema delta and an engine change in the score path (`trick.py`
  + `context.py`). No rulesets land until it is accepted.
- Other M16 milestones are independent; no cascading dependency.
- Do not tag v0.2.0 over this proposal — it is for maintainer review.
