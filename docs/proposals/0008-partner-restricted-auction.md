# 0008 — Partner-restricted auction for the two-seat push (Schieber Jass)

**Status:** proposal for M16. Targets the blocker recorded in
`inputs/docs/decisions/0008-schieber-jass-blocked-two-seat-push.md`
(Schieber Jass blocked: the push is a two-seat contract negotiation the
auction model cannot express).

## Problem

Schieber Jass (Swiss Jass) is a four-player partnership point-trick game
on the 36-card pack. Its defining feature — the one the game is named
after — is the **push** (*schieben*): after the deal, **forehand proposes
a contract, and forehand's partner must then choose the final contract**.
The two partners negotiate; the opponents never bid. Contracts are the
four suits (single/double scoring), *Obenabe* (no trumps, treble) and
*Undenufe* (no trumps, inverted suit order, quadruple).

The DSL's auction mechanics are turn-based and seat-cycling.
`auction.ladder` (Skat) and `auction.rounds` (Pinochle) advance
seat by seat from `firstBidder` around the table; every call is made by
the seat whose turn it is; a round ends on a condition such as
`firstToAccept`, `threeHavePassed` or `allSeatsHaveBid`. There is no way
to restrict a round to two specific seats, and no way to make the partner
(the seat two places away) the second bidder.

## The idiom

A new auction round mode, `restrictedSeats`, on an `auction.rounds` block:

1. The round declares a **bidder set** — e.g. `{seat: forehand, seat:
   partner}`, resolved by a context expression (`partnerOf(seat)`).
2. The round runs only in that set; opponents are skipped entirely.
3. The **second caller is the partner**, not the next seat — a
   `partnerSecond` flag on the round.
4. The round ends on `firstToAccept` within the restricted set (or an
   equivalent `allPass` variant).

The context expression for "the partner of seat S" is already a natural
table-level fact (seat S ± 2), so no new context function is strictly
required; the flag and the restricted bidder-set are the new engine work.

## What is and is not unblocked

- **Unblocked:** Schieber Jass via the two-seat push. Its other expressible
  features (French-36 deck, non-natural trump rank, Jass trumping rule,
  +5 last trick / +100 match bonus, single/double/treble/quadruple
  multiplier) already work today via `strength(c)`, `trumping` rules
  and score effects.
- **Not unblocked:** the Weis / Stöck declarations (optional in the
  catalogue) — a separate declaration mechanic, a different profile or a
  later proposal.
- **Not unblocked:** other partnership games whose contract is negotiated
  between two partners — they are blocked by the same idiom and would be
  unblocked by the same schema delta.

## Alternatives considered

- **`auction.ladder` with `only: partner` + `rotateTo: partner`.**
  Rejected: a round can declare an `after` condition but not a bidder
  set, and `rotateTo` moves the *seat* of the next bidder — it does not
  let a round skip opponents while running in a non-adjacent order.
- **Set the partner as `firstBidder`.** Rejected: the push is forehand
  proposing then partner finalizing; partner as first bidder flips the
  order.
- **Two consecutive auction rounds.** Rejected: the push is a single
  negotiation where the partner sees the proposed contract before
  agreeing or redirecting; two rounds would give the opponents a chance
  to react to the proposal, which the rules forbid.

## Consequences

- Needs a schema delta and an engine change in the auction path. No
  rulesets land until it is accepted.
- Independent of M15's `auction.numericBid` idiom; no cascading
  dependency.
- Do not tag v0.2.0 over this proposal — it is for maintainer review.
