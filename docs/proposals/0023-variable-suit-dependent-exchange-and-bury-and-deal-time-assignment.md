# 0023 — Variable-count suit-dependent exchange, multi-card bury, and deal-time point assignment (Pedro / Cinch)

**Status:** proposal for M16. Targets the blocker recorded in
`inputs/docs/decisions/0023-pedro-cinch-blocked-purge-replenish.md`
(Pedro / Cinch blocked: the purge and replenish is a variable-count, suit-dependent exchange).

## Problem

Pedro / Cinch's defining feature is the **purge and replenish**: after the high bidder names the trump suit, every player discards all their non-trump cards (a count that depends on each player's hand composition) and is dealt back to six cards; the dealer then picks out all the trumps from the remaining undealt deck plus sufficient other cards to make six, and the dealer must take all the trumps (so the dealer's hand may exceed six).

Two wrinkles:

1. **The bury.** A player who starts with more than six cards (all trumps) must play more than one card to the first trick, played as a face-up stack where the top card counts and the others are buried (out of play), and it is illegal to bury any of the scoring trumps.
2. **The trump two scores to the dealt seat**, not the trick winner — a static deal-time assignment, not a trick-win assignment.

## The idiom

Three new mechanics:

- **`exchange.suitReplenish`** — a variable-count, suit-dependent exchange: "discard all cards of a suit and draw back to N", with a per-player count determined by hand composition, plus a dealer picking up all cards of a suit from the undealt deck with a resulting variable hand size.
- **`trick.bury`** — a multi-card play in which the player plays N cards at once as a face-up stack, only the top counts as the card played to the trick, the others are buried out of play, with a legality constraint on which cards may be buried (the scoring trumps may not).
- **`score.dealTimeAssignment`** — a card whose point is assigned to the seat that was dealt it (a static deal-time assignment), not to the trick winner.

## What is and is not unblocked

- **Unblocked:** Pedro / Cinch via all three features. Its expressible core (French 52 deck, 9-card deal, 7–14 ascending bid ladder, trump/low-pedro strength, follow-or-trump trick play, make/set scoring, 62-point win target) already works.
- **Not unblocked:** other games whose defining features are variable-count suit-dependent exchanges, multi-card buries, or deal-time point assignments.

## Alternatives considered

- **Reuse `exchange.discardTo`.** Rejected: fixed count, fixed zones — no variable, hand-composition-dependent discard and draw.
- **Single-card trick play.** Rejected: the bury plays N cards at once, with N−1 set aside.
- **Trick-win scoring.** Rejected: the trump two's point goes to the dealt seat, not the trick winner.

## Consequences

- Needs a schema delta and engine changes in the exchange, trick-play and score paths. No rulesets land until it is accepted.
- Distinct from M15's `auction.numericBid` (M15) and M16 proposals; no cascading dependency. Note: Pedro's 7–14 bid is a fixed ladder and does NOT share M15's numeric-bid idiom (unlike Bid Euchre); the numeric-bid idiom is for Bid Euchre only.
- Do not tag v0.2.0 over this proposal — it is for maintainer review.
