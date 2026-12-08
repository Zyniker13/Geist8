# 0010 — Fixed-target complement capture (Escoba)

**Status:** proposal for M16. Targets the blocker recorded in
`inputs/docs/decisions/0010-escoba-blocked-complement-capture.md`
(Escoba blocked: the complement-to-15 capture is a fixed-target match the
capture modes don't evidence).

## Problem

Escoba's defining feature is its capture rule: the card played captures
any one set of table cards which, together with the played card, add up
to a fixed target (15). A played card of value *v* captures a set of
table cards whose values sum to 15 − v.

The only fishing/capture ruleset in the repo is Scopa, whose capture is
a different predicate: a played card captures a face-up card of equal
value, or a set of two or more face-up cards whose values sum to the
played card's value. Escoba's complement-to-15 is not that predicate, and
`capture.match` is free-form in the schema — there is no evidence in the
repo that a fixed-target complement mode exists, and the authoritative
validator is not in this repository to confirm one.

## The idiom

Add a new capture match mode to the DSL:

- `capture.match: "complementTo"`, with a new `capture.target` (int)
  field. The played card is captured against a set of table cards
  whose values sum to `target − playedCardValue`.

The context expression for capture validation would evaluate the table
cards against this fixed target.

## What is and is not unblocked

- **Unblocked:** Escoba via the complement-to-15 capture. Its Spanish 40
  deck, capture values, staggered deal, sweeps, four fixed points and
  21-point target are already expressible via the Scopa template.
- **Not unblocked:** other fishing/capture games whose defining capture
  is a fixed-target complement (if any appear in later waves) — they are
  blocked by the same idiom.
- **Not unblocked:** the authoritative validator confirming the mode —
  the validator is not in this repository; the proposal is for
  maintainer review, not a ship.

## Alternatives considered

- **Reuse Scopa's `singleOrSetSum`.** Rejected: a played card captures a
  set summing to the played card's own value, not to a fixed target.
- **Arithmetic in a score phase.** Rejected: capture is a card-movement
  operation, not a score-phase; the set choice is made at capture time.
- **A new capture mode without a schema delta.** Rejected: `capture.match`
  is free-form, so adding a new mode name without updating the schema,
  check_proposed, and the validator would ship an unvalidated mode.

## Consequences

- Needs a schema delta, an engine change in the capture path, and a
  validator confirmation. No rulesets land until it is accepted.
- Independent of M15's `auction.numericBid` idiom; no cascading dependency.
- Do not tag v0.2.0 over this proposal — it is for maintainer review.
