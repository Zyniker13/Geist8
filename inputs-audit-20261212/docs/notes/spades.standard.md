# Spades (spades.standard)

- Rule source: [Pagat: Spades](https://www.pagat.com/auctionwhist/spades.html), read 2026-12-12.
- Mechanic family: `deal`, `auction.rounds`, `trick-play`, `score`.

## Variant choices

- Partnership Spades for four: one bid each, partners' bids added, spades may not be led until broken, 10 points for each trick bid.
- Nil bids are allowed (`nil`), worth 100 either way. Blind nil is left out.
- Bags count 1 point each and ten bags cost 100 points (`sandbags`). Game is 500 by default.

## Inferred or simplified

- When both sides pass the target on the same deal and are level, further deals are played. The rule page does not settle that case in the basic game.
- A bid of zero is always a nil bid when `nil` is on; with it off the lowest bid is one.
- The first dealer is found by a high cut.
- Nothing here has been run. The Parlor engine is not in this repository.

## Official-rules assessment (2026-12-12)

- Official rules: None. No governing body publishes rules for this game. Searches found card makers, game sites and local tournament sheets only, and Pagat names none.
- Sources compared:
  - https://www.pagat.com/auctionwhist/spades.html, authoritative, not official, read 2026-12-12.
  - https://bicyclecards.com/rules/spades, authoritative, not official, read 2026-12-12.
- Usable: yes, in our judgment. Both are free to read with no sign-up or terms. Pagat is copyright John McLeod; Bicycle is copyright Bicycle Cards, all rights reserved. Facts only, our own words.
- Set aside: nothing.

### Other rulesets of this game

- Pagat's basic partnership game: the file follows it rule for rule (one bid each from the dealer's left, no passing, nil at 100, no spade lead until broken, 10 a trick bid, bags at 1 point, 100 off for every ten bags with the extra bags carried on, minus 10 a trick for a failed bid, 500 up, higher score wins when both pass 500).
- Bicycle's game: the lowest bid is one and nil is not mentioned; a side that fails its bid scores nothing instead of losing points; the target is agreed, 500 being common and 200 for a short game; a tie for the lead is settled by another deal. With `nil` off the file plays this game except for the failed bid.

### Differences found and fixed

- None in the rules. The Bicycle page was added to `sources`; version raised to 2.0.1.

### Differences kept

- A failed bid loses 10 a trick bid (Pagat). Bicycle scores nothing for it. The sources disagree, so this is a variant choice.
- Nil is on by default (Pagat's basic game). Bicycle has no nil. The `nil` option covers both.
- Blind nil is left out. Pagat gives it as something some players allow.
- The first dealer is found by a high cut (Bicycle). Pagat says only that the first dealer is chosen at random.
- Level scores at the end are played off with another deal (Bicycle). Pagat does not settle the case.
- Tricks taken by a failed nil bidder count as bags and not towards the partner's bid. Pagat gives this as the usual rule and names the other way as a variation.

### Cannot be expressed yet

- Nothing.

### Not checked

- Nothing.
