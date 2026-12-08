# 0022 — Numeric-bid idiom for Bid Euchre (and not just Bid Euchre)

**Status:** proposal for M15. Targets the blocker recorded in
`docs/decisions/0023-bid-euchre-investigation.md` (Bid Euchre blocked: no DSL
idiom for a bidder-chosen integer trick-count + trump suit). Sibling records
`0023` (Pedro / Cinch) and `0024` (Preferans) record their own independent
blockers; none of them shares the two-part numeric bid, so this proposal
concerns Bid Euchre only.

## Problem

Bid Euchre's bid is **two-part and free**: an integer trick-count (1..N,
N profile-dependent) **plus** a trump suit (or no-trump). Each successive
bid must **exceed** the previous bid's trick-count. Two features of the
DSL's existing auction model cannot express this:

- `auction.ladder` ranks (level, strain) pairs ordered lo→hi with strain
  inner. Bidding "4 hearts" over "4 spades" is legal under the ladder —
  the exact move Bid Euchre forbids.
- `auction.rounds` calls carry a single optional `param` with
  `paramValues`. A two-param call (count + suit) is not expressible, and no
  ruleset in the repo does it.

The M12 Napoleon pattern (decision 0020) — discrete bid levels (pass / 3 /
4 / 5 / 10) as separate `auction.rounds` calls, each guarded by
`deal.bid[seat] < N` — does not generalize: Bid Euchre's bid range is a
free integer per profile, not a fixed small ladder.

## The idiom

A new block `auction.numericBid` on the round, alongside `auction.rounds`:

1. A new call kind `numericBid` that carries **two params** — `count` (an
   integer in `[min, max]`) and `suit` (`H/D/C/S` or `NT`).
2. A `bid.increase` comparison in the round: a new call is legal iff the
   caller is seat ≥ the previous bidder and `call.count > current.count`
   (the trick-count must strictly increase; the suit may change).
3. A `bid.accept` call that closes the auction and assigns
   `declarer` / `bid` / `bid.suit` to the auction state (the same `sets`
   pattern as Napoleon's `announce`).
4. An `allPass` redeal variant, like Skat's all-pass handling (decision 0006),
   for the "every other player passes, dealer is forced to bid" edge.

## What is and is not unblocked

- **Unblocked:** Bid Euchre itself — `auction.numericBid` records the
  bidder-chosen integer trick-count + trump suit and the strict-increase
  rule. The deck-family choice (double deck, 24/32/48, ranges 8–12) is
  still an honest per-profile choice; the proposal leaves the range and
  deck as the ruleset's own decision.
- **Not unblocked:** the equal-card tie-break in trick play (first-played-
  of-equals wins). The double-deck spec can be expressed (proven by the
  pinochle double-deck) but the tie-break needs an engine-level rule.
- **Not unblocked:** Pedro / Cinch (0023) — a fixed ladder of point totals
  is expressible today; its blocker is the purge-and-replenish, a
  variable-count suit-dependent exchange.
- **Not unblocked:** Preferans (0024) — whist round + three-tier ledger
  are unrelated to the numeric-bid idiom.

## Alternatives considered

- **Reuse `auction.ladder` with a two-part key.** Rejected: the strain-
  inner ordering is wrong for Bid Euchre (it allows "4 hearts" over "4
  spades", which the rules forbid).
- **Two `auction.rounds` calls (count then suit).** Rejected: the
  bidder must pick count and suit in one atomic call; splitting them
  would let one player see a count before naming a suit.
- **Numeric `sets` via `let`/`add` effects.** Rejected: same class as the
  Napoleon idiom — it does not express the free integer or the strict-
  increase rule.

## Consequences

- Needs a schema delta (a new `auction.numericBid` block) and an engine
  change in `auction.py`. No rulesets land until it is accepted.
- Pedro / Cinch and Preferans stay blocked; they do not need this idiom.
- Do not tag v0.2.0 over this proposal — it is for maintainer review.
