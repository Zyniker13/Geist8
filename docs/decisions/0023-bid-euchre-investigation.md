# 0022 investigation (2026-12-05) — Napoleon's fixed ladder does not unblock Bid Euchre

## Context

Napoleon (M12, decision 0020) introduced a "numeric bid" by auctioning discrete bid levels (pass / 3 / 4 / 5 / 10) as separate `auction.rounds` calls, each guarded by `deal.bid[seat] < N`. STATUS.md M13 pointer anticipated that Bid Euchre (0022) might be unblocked by this. This doc records the investigation.

## Decision

Bid Euchre stays blocked. The Napoleon idiom does not generalize to Bid Euchre:

1. Bid Euchre's bid is a **bidder-chosen integer trick-count** (1..N, N profile-dependent) **plus** a trump suit or no-trump, and each new bid must **exceed the previous bid's trick-count** — "4 spades" over "3 hearts", never "4 hearts" over "4 spades". The Napoleon pattern works because Napoleon's levels are a fixed small ladder (3, 4, 5, 10); each level is a distinct call and the allowed-guard is `< N`. For Bid Euchre the bidder must pick a free integer in 1..N per turn; no call carries a free-integer param, and no ruleset in the repo does this.
2. `auction.ladder` (Skat) ranks (level, strain) pairs ordered lo→hi with strain inner: `[(1,H),(1,D),(1,C),(1,S),(1,NT),(2,H),...]`. Bidding "4 hearts" over "4 spades" is a legal rank — exactly the move Bid Euchre forbids. Ladder also has no notion of per-profile max N (it would need levels [1..N], a per-profile literal, which is fine, but the strain-inner ordering is wrong).
3. `auction.rounds` `param` supports a single param with `paramValues`; a two-param call (count + suit) is not expressible, and no ruleset in the repo does it.
4. The double-deck (first-played-of-equals wins) deck family is expressible at the deck-spec level (`copies`, proven by pinochle double-deck) but the equal-card tie-break in trick play was not verified against the engine — a further gap.

What IS expressible and confirmed: bower trump order via `isRight`/`isLeft`/`suitOf`/`strength` defs; trump/declarer-from-bid via `auction.rounds` `sets`/`onCall`; Euchre trick play; set-scoring with `let`/`add` once a bid-count var exists.

## Consequences

Bid Euchre remains under Needs the Maintainer (0022). A schema delta or a DSL idiom for a bidder-chosen integer bid with a distinct "increase trick-count" comparison — or a new `auction.numeric` mechanic — would be required before M13. Defer M13 until that lands, or reprioritize.
