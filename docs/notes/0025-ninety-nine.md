# 0025 — Ninety-Nine (Trick Game): the premium round built as `auction.premium`

## What was built

Ninety-Nine (the catalogue's exact-bid trick game, not the drinking game)
ships as `proposed-rulesets/0025/ninety-nine.ruleset.json` on three pieces:

- **`auction.premium`** (`parlorlab/premium.py`, decision 0025's blocker):
  the two-tier declare/reveal negotiation. The player left of the dealer has
  the first option; each seat in turn may pass, declare, or reveal. A reveal
  overcalls a declare and the round ends immediately (the top tier stands,
  priority to the earlier offer); after a declare the remaining seats each
  get one response (pass or reveal) and when the responses run out the
  declare stands. All-pass ends the round with no premium. The winning seat
  and tier are written to `deal.declarer` / `deal.premium`.
- **`exchange.discardTo` `toSeat`** (`parlorlab/discards.py`): the
  bid-cards go to each seat's OWN face-down `bidCards` zone (the bid is
  derived from that seat's bid-card suits), so the discard needs a per-seat
  destination — `toSeat: "bidCards"` writes to the acting seat's zone.
- **The bid from the bid-cards**: a `bidValue(s)` def sums the bid-cards'
  suit-values (clubs 3, diamonds 2, hearts 1, spades 0); the score phase's
  `before` effect writes `deal.bid[s]` from it. The bid is secret (the zone
  is face down, exposed only at scoring).

## The cross-deal trump

The first deal is no-trump; each later deal's trump comes from how many
players fulfilled their previous contract (clubs 3, hearts 2, spades 1,
diamonds 0). This is cross-deal state: a `match`-scope `prevSucceeded`
variable, set at the end of each deal's score phase and read by the next
deal's `then` effect (`trumpFromPrevious()`). This required one engine fix:
the deal phase's `then` effects did not load the ruleset's defs, so
`trumpFromPrevious()` was an unknown function at deal time; `_load_defs` is
now called before `run_effects` in `apply_deal` (`parlorlab/deal.py`).

## Scoring

Three components per deal: trick score (1 per trick taken), contract score
(10 if all three fulfilled their contracts, 20 if two, 30 if one — paid to
each seat that fulfilled its own), and the premium score (30 declare / 60
reveal to a successful premium bidder, or to each opponent on failure). The
first player to 100 wins.

## Simplifications

- The premium's "raise to a revelation in response" (Parlett's full process,
  where a declare-holder may raise after a later reveal) is modelled as the
  reveal simply standing: once a reveal is made the round ends, so the
  declare-holder has no further word. The two-tier priority (reveal overcalls
  declare) and the single-winner outcome are preserved; the raise-back is a
  nuance the reference interpreter records as simplified.
- The rubber (three games) and the "premium of 100 added at 100+" settlement
  are not modelled; the target check plays on.

## Verification

- `tests/test_premium.py`: 4 tests — the first bidder is left of the dealer,
  a reveal overcalls a declare, an uncalled offer ends the round, all-pass
  ends it with no premium.
- `tests/test_discard_toseat.py`: 2 tests — each discard goes to the acting
  seat's own zone, and conservation holds.
- `scripts/check_proposed.py`: OK.
- End-to-end probe: three seeds finish in ~2 deals with scores reaching the
  100 target (34/103/130, 105/96/96, 99/132/36).
- 1,000-game playtest: see STATUS.md.