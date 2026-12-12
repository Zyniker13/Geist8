# Pinochle (pinochle.standard)

- Rule source: [Pagat: Pinochle](https://www.pagat.com/marriage/pinmain.html), read 2026-12-12.
- Mechanic family: `deal`, `turn-play` (bidding, naming trump, passing), `show`, `trick-play`, `score`.

## Variant choices

- Partnership auction Pinochle for four with a 48-card pack, 12 cards each, a lowest bid of 250 and a pass of four cards each way between the declarer and partner.
- Melds are valued as the rule page lists them, in the scale where a run is 150.
- Players must head the trick when they can. Of two identical cards the first played wins.
- Game is 1500 by default; if both sides get there on one deal the declarer's side wins.

## Inferred or simplified

- Melds are found by the engine through a `pinochle.meld` helper and shown in a `show` phase. The helper must value a hand as the rules text says; its code is not in this repository.
- The bidding and the passing are written in `turn-play`, because the example auctions cannot drop a player who has passed and nothing in the examples passes cards between partners.
- A declarer may not concede a hand before play.
- The first dealer is found by a high cut.
- Nothing here has been run. The Parlor engine is not in this repository.

## Official-rules assessment (2026-12-12)

- Official rules: None. No governing body publishes rules for single-deck partnership pinochle. An "American Pinochle Association" is named in passing by Wikipedia as a body that plays the double-deck game; no site of its own could be found, and it publishes nothing for this game that we could locate.
- Sources compared:
  - [Pagat: Pinochle](https://www.pagat.com/marriage/pinmain.html), authoritative, not official, read 2026-12-12. Copyright notice names its two authors, 1996 to 2009.
  - [Wikipedia: Pinochle](https://en.wikipedia.org/wiki/Pinochle), independent secondary, not official, read 2026-12-12. Text under a free licence.
- Usable: yes, in our judgment. Both pages are free to read on their publishers' own sites with no sign-up, payment or terms to accept. Only facts were compared; all wording here is our own.
- Set aside: [Bicycle: Pinochle](https://bicyclecards.com/rules/pinochle-2) was read but describes only the two-hand game, so it does not bear on this file.

### Which game this file is

The file is the four-hand partnership auction game on the Pagat page `marriage/pinmain.html`: 12 cards each, lowest bid 250, trump named and then four cards passed each way between the declarer and partner. It is not the game on [Pagat: Auction Pinochle](https://www.pagat.com/marriage/auction_pinochle.html), which is for three active players with 15 cards each, a three-card widow, a lowest bid of 300 and settlement in chips after every hand. The `sources` entry already pointed at the right page; the `classification.pagat` key did not.

### Other rulesets of this game

- Pagat's own variations: no extra score for one spare king or queen with a run; the later trick rule under which a player need only head the trick when trump is led; all scores divided by ten; chip scoring; no passing. The file follows the page's main rules in each case.
- Wikipedia describes a looser family: a usual lowest bid of 150, a pass of two, three or four cards, game at 1000 or 1500, and four ways of counting cards in tricks (ace 11, ten 10, king 4, queen 3, jack 2; or ace and ten 10, king and queen 5; or ace, ten and king 10 each; or the last divided by ten). Every scheme gives 250 with 10 for the last trick. The file uses aces, tens and kings at 10 each, which is Pagat's main rule.
- Double-deck pinochle is a separate file, `pinochle.double-deck`.

### Differences found and fixed

- `classification.pagat` said `marriage/auction_pinochle`, the three-hand widow game. It now says `marriage/pinmain`, the page the file was written from. No rule text or effect changed.
- `sources` now also lists the Wikipedia article as a secondary source.

### Differences kept

- Card points: aces, tens and kings 10 each and 10 for the last trick (Pagat main rule) rather than the 11-10-4-3-2 count. Variant choice; the deal total is 250 either way.
- Heading the trick is compulsory in every suit, including over partner (Pagat main rule; the later rule limits it to trump leads). Variant choice.
- Lowest bid 250 and a four-card pass (Pagat main rule; Wikipedia gives 150 and two to four cards as common). Variant choice.
- When the first three players pass, the dealer must bid but may bid above 250; Pagat has the dealer take the bid at exactly 250. Harmless looseness.
- A declarer whose melds leave the bid out of reach, or who wishes to throw the hand in, must still play it out. Pagat lets the side concede, losing the bid while the opponents score their melds only. Simplification.

### Cannot be expressed yet

- Pagat lets the non-declaring side keep melds that consist only of nines of trumps even when it wins no trick point. The meld phase records one total per side, so the score phase cannot tell such melds apart. PIN-6.3 therefore withholds all of that side's melds when it takes no counter and not the last trick.

### Not checked

- Whether the meld helper values hands as PIN-4.2 lists them; its code is in the engine.
- The catalogue table in `docs/CATALOGUE.md` still links this game to the three-hand Auction Pinochle page. That file is outside this assessment's remit and was left alone.
