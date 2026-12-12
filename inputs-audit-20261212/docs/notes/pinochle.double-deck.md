# Double Deck Pinochle (pinochle.double-deck)

- Rule source: [Pagat: Double Deck Pinochle](https://www.pagat.com/marriage/pindd.html), read 2026-12-12.
- Mechanic family: `deal`, `turn-play` (bidding, naming trump), `show`, `trick-play`, `score`.

## Variant choices

- Four players in partnerships with 80 cards, no nines, 20 cards each. The lowest bid is 50; bids rise by any amount up to 60 and in fives above that.
- No cards are passed. The high bidder must hold a king and queen of the suit named; without any such pair the deal is thrown in and the bid is lost.
- Melds are valued in the small scale of the rule page, with its values for two, three and four of the same meld.
- Aces, tens and kings count 1 each and the last trick 2. Game is 500 by default; the bidding side wins if both sides get there together.

## Inferred or simplified

- Melds are found by the engine through the `pinochle.meld` helper in its `double` mode. Its code is not in this repository.
- The rule that a side needs 20 in melds or 20 in tricks to score is a variation on the rule page and is left out.
- The bidding side may not throw in a hand it cannot make; every deal with a named trump is played out.
- The first dealer is found by a high cut.
- Nothing here has been run. The Parlor engine is not in this repository.

## Official-rules assessment (2026-12-12)

- Official rules: The National Pinochle Association (NPA) sanctions double-deck tournaments and has tournament rules, but they could not be read. Its public site carries tournament calendars, a referee list and blank score sheets; no rules document is linked from its public pages, and its "confidential documents" page returned an error. Pagat links only an archived copy of the NPA tournament rules, which we did not use because it is not on the body's own site.
- Sources compared:
  - [Pagat: Double Deck Pinochle](https://www.pagat.com/marriage/pindd.html), authoritative, not official, read 2026-12-12. Copyright notice names its author, 1996 to 2003.
  - [World of Card Games: How to play Double Deck Pinochle](https://worldofcardgames.com/how-to-play-double-deck-pinochle), independent secondary (an online card room's rules), not official, read 2026-12-12.
  - [National Pinochle Association](https://www.npapinochle.org/), the body's site, read 2026-12-12 for what it publishes. Its official score sheet has a column for saved meld and lines for sets, bonuses and renege penalties, but states no values.
- Usable: yes for the two rule pages, in our judgment: free to read on their publishers' sites with no sign-up, payment or terms. The NPA rules are not usable today because they are not published openly on the NPA site.
- Set aside: the archived copy of the NPA tournament rules (not on the body's own site); [Wikipedia: Pinochle](https://en.wikipedia.org/wiki/Pinochle), read, but its double-deck section gives a scale ten times larger with a lowest bid of 500 and too little detail to compare.

### Other rulesets of this game

- NPA tournament form, known here only through Pagat's summary: higher values for some melds, notably 25 for a run and 15 for a single pinochle. Our file uses 15 and 4, the common scale. Not compared further because the NPA document could not be read.
- "Rule of 20" form (a variation on Pagat, the standard rule on World of Card Games): a side needs 20 in melds to score melds and 20 in tricks to score anything, and a bidding side short of either loses its bid. Our file does not apply it.
- Card-passing forms (bidder and partner exchange one to four cards): a variation on Pagat, absent from our file.
- World of Card Games also ends the auction at once on a bid of 250 and ends the game for a side that falls to minus 1000. Neither is on Pagat or in our file.

### Differences found and fixed

- No rule differed from Pagat's main rules. `sources` now also lists the second rule page and the NPA site (as context, since its rules were not read).

### Differences kept

- Meld scale 15 for a run and 4 for a pinochle, not the NPA's 25 and 15. Variant choice; worth a decision if the catalogue wants an NPA form.
- No minimum of 20 in melds or tricks. Variant choice: Pagat's main rules have none, the second source does.
- When the first three players pass, the dealer must bid but may bid above 50; both sources force a bid of exactly 50. Harmless looseness.
- The bidding side may not throw in a hand it cannot make; both sources allow the hand to end early. Simplification.

### Cannot be expressed yet

nothing

### Not checked

- The NPA tournament rules themselves: `npapinochle.org` links no rules from its public pages and its confidential-documents page failed with a client error.
- Whether the meld helper values hands as PDD-4.2 lists them; its code is in the engine.
