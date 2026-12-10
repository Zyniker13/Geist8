# 0045 — `auction.numericBid`: a bidder-chosen integer trick-count plus a suit

## Context

Bid Euchre (catalogue 0022) is blocked by the bid model. Its bid is **two-part
and free**: an integer trick-count (1..N, N profile-dependent) **plus** a trump
suit (or no-trump), and each successive bid must **exceed the previous bid's
trick-count** — "4 spades" over "3 hearts", never "4 hearts" over "4 spades".
`docs/decisions/0023-bid-euchre-investigation.md` records that no existing idiom
expresses this:

- `auction.ladder` ranks (level, strain) pairs with strain inner, so "4 hearts"
  over "4 spades" is a legal rank — exactly the move Bid Euchre forbids.
- `auction.rounds` calls carry a single optional `param` with `paramValues`; a
  two-param call (count + suit) is not expressible.
- The M12 Napoleon pattern (discrete bid levels as separate calls, each guarded
  by `deal.bid[seat] < N`) does not generalize: Bid Euchre's bid range is a free
  integer per profile, not a fixed small ladder.

The ROADMAP's 2026-12-08 maintainer decision approves `auction.numericBid` "if
the existing ones can't", and 2026-12-10 reaffirms "build the mechanics, not only
proposals. Ship Bid Euchre with the simplest idiom that plays it."

## Decision

Add a `numericBid` call kind to `auction.rounds`, implemented in
`parlorlab/auction.py`:

1. A call with `"kind": "numericBid"` carries **two params** — `count` (an
   integer in `[min, max]`) and `suit` (`H/D/C/S` or `NT`). The move carries
   both: `{"seat": s, "call": id, "count": n, "suit": "S"}`.
2. A `bid.increase` gate: a numericBid is legal iff `count > current.count`
   (the trick-count must strictly increase; the suit may change), where
   `current.count` is the highest count bid so far this deal (0 before any bid).
3. The call's `sets` write `deal.bid[seat] = count` and `deal.bidSuit[seat] =
   suit`; the highest bidder at close is the declarer (the existing
   `_close_auction` declarer selection, extended to read the numeric bid).
4. `allPass: redeal` works as in `auction.rounds` (every seat passes → redeal).

The engine change is contained to `parlorlab/auction.py`: `_call_values` gains a
numericBid branch that yields the (count, suit) pairs, `legal_auction_moves`
gates numericBid calls by the strict-increase rule, and `apply_auction_call`
writes both params and records the bid for declarer selection.

## Consequences

- Bid Euchre ships (`proposed-rulesets/0022/bid-euchre.ruleset.json`): a double
  deck (24/32/48 by profile), the numeric bid, Euchre trick play with bower
  trump order, and set scoring against the bid.
- The schema needs no delta: `mechanic` is a free string and `params` a free
  object in the snapshot schema; the snapshot checker validates mechanics by
  handler registration, not a mechanic-name enum.
- Pedro / Cinch (0023) and Preferans (0024) are checked for the same idiom; the
  investigation records that they do **not** share the two-part numeric bid, so
  they are not unblocked by this and keep their own decision records.