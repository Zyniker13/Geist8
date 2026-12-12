# Oh Hell! (oh-hell.standard)

- Rule source: [Pagat: Oh Hell!](https://www.pagat.com/exact/ohhell.html), read 2026-12-12.
- Mechanic family: `deal`, `auction.rounds`, `trick-play`, `score`.

## Variant choices

- Three to seven players. Deals run from the starting size down to one card each and back up: 10 cards with three to five players, 8 with six, 7 with seven.
- The next card of the pack is turned for trump; a deal that uses the whole pack is played without trumps.
- The dealer may not make the bids add up to the number of tricks (`hook`, on by default).
- Two scorings (`scoring`): one point a trick plus 10 for an exact bid, which is the default, or 10 plus the bid for an exact bid and nothing otherwise.

## Inferred or simplified

- Players tied for first place play further deals of the starting size. This tie-break is our choice.
- The size of each deal is worked out from the deal number, so the deal phase gives cards with effects in place of fixed packets.
- The first dealer is found by a high cut.
- Nothing here has been run. The Parlor engine is not in this repository.

## Official-rules assessment (2026-12-12)

- Official rules: None. No governing body publishes rules for this game. Pagat's description came from a rule keeper of a players' club, which is not a governing body.
- Sources compared:
  - https://www.pagat.com/exact/ohhell.html, authoritative, not official, read 2026-12-12.
  - https://bicyclecards.com/how-to-play/oh-pshaw/, authoritative, not official, read 2026-12-12. Bicycle lists the game under the name Oh Pshaw.
- Usable: yes, in our judgment. Both are free to read with no sign-up or terms. Pagat is copyright John McLeod; Bicycle is copyright Bicycle Cards, all rights reserved. Facts only, our own words.
- Set aside: nothing.

### Other rulesets of this game

- Pagat's main description: three to seven players; deals of 10 cards (8 with six players, 7 with seven) down to one and back up; highest card deals first; next card turned for trump; the dealer may not make the bids add up; two scorings. The file follows it rule for rule.
- Bicycle's Oh Pshaw: the deals start at one card each and grow by one (13 deals with four players, 10 with five, about 15 with three); the bids may add up to the number of tricks; an exact bid scores 10 plus the bid and anything else nothing, with one point a trick named as a variant; the winner gets 10 more points. With `hook` off and `scoring` set to `exactOnly` the file plays this game except for the order of the deals and the winner's bonus.

### Differences found and fixed

- None in the rules. The Bicycle page was added to `sources`; version raised to 2.0.1.

### Differences kept

- Order of the deals: down from the largest and back up (Pagat). Bicycle goes up from one card. Variant choice; no option exists.
- Default scoring is one point a trick plus 10 for an exact bid, which Pagat calls the most widespread. Bicycle's main scoring is the file's `exactOnly`.
- The hook is on by default (Pagat's main rule). Bicycle does not have it.
- A tie for first is played off with further deals of the largest size. Pagat gives this for the form with a single winner; Bicycle does not cover ties.
- A deal that uses the whole pack is played without trumps (both sources). With the file's deal sizes it never happens.

### Cannot be expressed yet

- Nothing.

### Not checked

- Nothing.
