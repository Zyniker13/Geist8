# 0061 — Ninety-Nine's premium round is expressible: `auction.premium` + `toSeat` (decision 0025)

## Context

Ninety-Nine (Trick Game, catalogue 0025) was recorded as blocked on its
premium declare/reveal round: a two-tier, out-of-turn, conditional
overcall/raise negotiation the DSL's auction mechanics didn't evidence. The
ROADMAP's 2026-12-08 correction says to build rather than defer, and the
standing goal requires a real attempt before a game stays blocked.

## Finding

The premium round is a **tiered overcall state machine**, not a general
auction: turns cycle left of the dealer, each seat may pass / declare /
reveal, a reveal overcalls a declare, and the top tier stands. That is a
small, self-contained mechanic — `auction.premium` (`parlorlab/premium.py`)
— with no dependency on the ladder or numeric-bid machinery:

- `firstBidder` names the opening seat (default `left(dealer, 1)`).
- With no standing offer, the turn seat may `pass`, `declare`, or `reveal`.
- A `reveal` ends the round immediately (the top tier stands; priority to
  the earlier offer, so two reveals resolve to the first).
- After a `declare`, the remaining seats each get one response (`pass` or
  `reveal`); when the responses run out the declare stands.
- All-pass ends the round with no premium.
- The winner is written to `deal.declarer` / `deal.premium`.

Two smaller primitives came with it:

- **`exchange.discardTo` `toSeat`** (`parlorlab/discards.py`): the
  bid-cards go to each seat's OWN face-down zone, so the discard needs a
  per-seat destination. `toSeat` naming the destination zone writes the
  discarded cards to the acting seat's own instance of that zone.
- **Deal `then` effects load defs** (`parlorlab/deal.py`): the cross-deal
  trump reads a `trumpFromPrevious()` def, but `apply_deal`'s `then` effects
  ran without `_load_defs`, so the def was an unknown function at deal time.
  `_load_defs` is now called before `run_effects` in the `then` path. This
  is a general fix — any ruleset whose deal `then` calls a def was broken.

## Decision

Build `auction.premium` as a general mechanic, ship
`proposed-rulesets/0025/ninety-nine.ruleset.json` on it (plus `toSeat` and
the deal-defs fix), and record decision 0025's blocker as surmounted. The
premium round, the bid-cards, the cross-deal trump, the trick play, and the
three-component scoring are all expressible.

## Consequences

- Ninety-Nine plays end-to-end: deal, bid-cards, the premium round, twelve
  cards to tricks, and the trick/contract/premium scoring; three seeds
  finish in ~2 deals with scores reaching the 100 target.
- `auction.premium` is seat-count-agnostic and reusable by any game with a
  tiered declare/reveal premium.
- The raise-back nuance (a declare-holder raising to a revelation after a
  later reveal) is simplified to "the reveal stands"; recorded in the notes.
- Tests: `tests/test_premium.py` (4), `tests/test_discard_toseat.py` (2).
  Playtest: see STATUS.md.