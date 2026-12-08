# 0009 — Mid-trick, out-of-turn, conditional actions (Brisca)

**Status:** proposal for M16. Targets the blocker recorded in
`inputs/docs/decisions/0009-brisca-blocked-mid-trick-exchange-arrastre.md`
(Brisca blocked: the seven exchange and arrastre are mid-trick, out-of-turn,
conditional actions).

## Problem

Brisca's two defining features, beyond its expressible core, are both
mid-trick, out-of-turn, conditional actions:

1. **The seven exchange.** A player who holds the 7 of the turned-up
   trump (or 7 or below) may exchange it for the trump card at any time,
   even mid-trick, provided that player has won at least one trick.
2. **The arrastre.** A player holding the trump ace may call "arrastro"
   when leading it; every player who has not yet played in that trick is
   then forced to play their best trump (or best card if void of trump).

The DSL's exchange mechanics are discrete pre-trick phases; `playAllowed`
/`leadAllowed` predicates are static. Neither can fire mid-trick on a
condition, out of turn.

## The idiom

Two new mechanics, both evaluated in the trick-play loop:

- **`midTrickExchange`** — a card exchange that may occur while a trick is
  being played, triggered by a condition (e.g. "player holds the 7 of
  trump, has won a trick"), and replaces the exchange phase.
- **`midTrickForce`** — a call made during a trick that forces the
  remaining players (those who have not yet played in the trick) to play
  a specified card or card-class, pausing the trick until they do.

## What is and is not unblocked

- **Unblocked:** Brisca via the two features. Its expressible core (Italian
  40 deck, point values, trump by last card dealt, overtrump optional,
  final-trick trump draw, 120-point over-60 scoring) already works today.
- **Not unblocked:** the core Brisca is a valid ruleset on its own, but
  it is not the catalogue-defined game; do not commit a partial.
- **Not unblocked:** other games whose defining features are mid-trick
  conditional actions (if any appear in later waves) — they are blocked by
  the same idiom.

## Alternatives considered

- **Discrete `exchange.kitty` / `exchange.discardTo` phases.** Rejected:
  they run before or between tricks, not mid-trick, and not out of turn.
- **Static `playAllowed` predicates.** Rejected: they evaluate the current
  trick state but cannot be triggered mid-trick by a call to force a
  specific card.
- **Two-phase deal (exchange before play).** Rejected: the exchange can
  happen in any trick, not just before the first.

## Consequences

- Needs a schema delta and an engine change in the trick-play loop. No
  rulesets land until it is accepted.
- Independent of M15's `auction.numericBid` idiom; no cascading dependency.
- Do not tag v0.2.0 over this proposal — it is for maintainer review.
