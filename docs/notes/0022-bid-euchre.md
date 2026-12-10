# 0022 — Bid Euchre (numeric bid)

## The game

Bid Euchre is a four-player partnership trick-taking game on a 48-card double
deck (two copies of the 24-card euchre pack: 9, 10, J, Q, K, A of each suit).
Each player is dealt twelve cards. Players bid in turn: a bid is **a number of
tricks (one to five) plus a trump suit**, and each successive bid must exceed
the previous bid's **trick count** (the suit may change). The highest bidder is
the declarer; their side must take at least the bid number of tricks.

The jack of trump (right bower) is the highest trump; the jack of the same
colour (left bower) is the second-highest trump and counts as trump. A side
that makes its contract scores the bid; a side that falls short is set and the
defenders score one. The first partnership to reach the target (ten by default)
wins.

## Why it was blocked, and how it is built

`docs/decisions/0023-bid-euchre-investigation.md` recorded that Bid Euchre's
bid is two-part and free — an integer trick-count plus a trump suit — and each
bid must strictly exceed the previous bid's trick count. Neither `auction.ladder`
(ranks (level, strain) pairs with strain inner, so "4 hearts" over "4 spades"
would be legal — the exact move Bid Euchre forbids) nor `auction.rounds` (a
single optional `param`) could express it.

The fix is a `numericBid` call kind in `auction.rounds`
(`docs/decisions/0045-auction-numeric-bid.md`):

- a move carries a `{count, suit}` param;
- `_numeric_bid_values` offers every (count, suit) with count strictly above
  the highest count bid so far;
- `_current_bid_count` reads the bid var's declared scope (a `seatDeal` bid
  lives in the seat scope);
- the applier exposes `call.count` / `call.suit` so the ruleset's `sets` write
  `deal.bid[seat]`, `deal.bidSuit[seat]`, `deal.declarer`, `deal.contractBid`
  and `deal.contractTrump`.

## The ruleset

`proposed-rulesets/0022/bid-euchre.ruleset.json`:

- deck: `euchre-24` with `copies: 2` (48 cards);
- deal: twelve to each of four;
- contract: one `auction.rounds` round with a `pass` call and a `numericBid`
  call (min 1, max 5, suits H/D/C/S), `allPass: redeal`;
- play: `trick-play` with the euchre bower `suitOf`/`strength` defs;
- score: `tricksWon(team(deal.declarer)) >= deal.contractBid` scores the
  declarer's team the bid, otherwise the opponents score one;
- end: first team to reach `options.target` (ten).

## Playtest

1,000 games, seed 1: **1,000/1,000 finished, clean**. Scoring verified correct
across seeds (made contracts score the declarer's team the bid; set contracts
score the opponents one).