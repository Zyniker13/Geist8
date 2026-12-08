# 0019 — Repeated, out-of-turn, conditional proposal exchange (Écarté)

**Status:** proposal for M16. Targets the blocker recorded in
`inputs/docs/decisions/0019-ecarte-blocked-proposal-exchange.md`
(Écarté blocked: the proposal exchange is a repeated, out-of-turn,
conditional negotiation).

## Problem

Écarté's defining feature (the **proposal exchange**, Scheicher §8) is a
repeated, out-of-turn, conditional negotiation:

- The non-dealer (first word) may either play or say "Je propose".
- The dealer may then buy, reject, or counter.
- To buy, the non-dealer lays down a number of cards (or his whole hand)
  and draws that many from the stock.
- After the first exchange, the non-dealer may propose again; the dealer
  may accept or reject again.
- The exchange continues **until the non-dealer decides to play, or the
  dealer rejects**. Play must begin at the latest when the stock is
  exhausted.
- The turned trump card may never be used to fill a hand.

Three independent features:

1. **The repeated proposal exchange** — a loop of out-of-turn proposals
   in which one seat proposes, the other buys or rejects, and the loop
   repeats until a player's choice.
2. **The forced overtake (Stichzwang)** — a player who cannot beat the
   highest card of the suit led must play a lower card of that suit if he
   can; if he cannot, he must trump; if he cannot, he may discard.
3. **Order-dependent, conditional bonuses** — a player who holds the
   trump king and declares it before his first play scores a point
   immediately, and points for winning tricks without having proposed /
   after a rejected proposal.

## The idiom

Three new mechanics:

- **`exchange.proposalLoop`** — a repeated, out-of-turn, buy/reject
  negotiation loop that ends on a player's choice (play) or a rejection
  (or stock exhaustion); the card count is chosen by the proposing player.
- **`trick.mustBeat`** — a dynamic, trick-state-dependent play obligation
  (the forced overtake): the player must beat the highest card of the
  suit led, or play a lower card of that suit, or trump, or discard —
  evaluated against the current trick state.
- **`score.orderBonus`** — an order-dependent, conditional bonus
  (the trump-king declaration point and the no-exchange special points).

## What is and is not unblocked

- **Unblocked:** Écarté via all three features. Its expressible core
  (Piquet 32 deck, five-card deal, turned trump, K-Q-J-A-10-9-8-7 rank
  with ace low, non-dealer lead, five tricks, three-of-five target)
  already works.
- **Not unblocked:** other games whose defining features are
  repeated-proposal exchanges, forced overtakes, or order-dependent bonuses.

## Alternatives considered

- **Reuse `exchange.discardTo`.** Rejected: it is a single-shot phase
  with a fixed `count`, not a loop of out-of-turn proposals.
- **Static `playAllowed`/`leadAllowed`.** Rejected: cannot depend on the
  current trick contents (the forced overtake).
- **Score-phase arithmetic.** Rejected: the order bonus is conditioned
  on the sequence of events, not on the final score.

## Consequences

- Needs a schema delta and engine changes in the exchange, trick-play and
  score paths. No rulesets land until it is accepted.
- Distinct from M15's `auction.numericBid`; no cascading dependency.
- Do not tag v0.2.0 over this proposal — it is for maintainer review.
