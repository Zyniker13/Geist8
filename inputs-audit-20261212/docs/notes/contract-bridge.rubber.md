# Contract Bridge, Rubber (contract-bridge.rubber)

- Rule sources: the Laws of Rubber Bridge (official) and [Pagat: Contract Bridge](https://www.pagat.com/auctionwhist/bridge.html).
- Mechanic family: `deal`, `auction.ladder`, `trick-play`, `score`.
- This file is a copy of a reference file from the engine's plan. The scoring numbers are not in the file: the engine helpers `bridge.score` and `bridge.honors` supply them.

## Official-rules assessment (2026-12-12)

- Official rules: American Contract Bridge League, "The International Code: Laws of Rubber Bridge 2014, North American Edition", effective April 2014.
- Sources compared:
  - https://cdn.acbl.org/wp-content/uploads/2015/02/Laws-of-Rubber-Bridge.pdf, official, read 2026-12-12 (Laws 1 to 9, 18, 22, 69 to 81 and Appendix 4).
  - https://www.pagat.com/auctionwhist/bridge.html, authoritative, not official, read 2026-12-12.
- Usable: yes, in our judgment. The law book is free to read on the league's own site with no sign-up, payment or terms to accept. It carries a 2014 copyright notice for the Western Hemisphere with all rights reserved, so we compare facts and use none of its wording. The Pagat page is copyright John McLeod.
- Set aside: nothing.

### Other rulesets of this game

- Chicago, or four-deal bridge: Appendix 4 of the same law book. The catalogue has it as the overlay `contract-bridge.chicago`; see that note.
- Duplicate bridge: World Bridge Federation, "The Laws of Duplicate Bridge 2017", linked from https://www.worldbridge.org/regulations/2017-laws-of-duplicate-bridge/ (read 2026-12-12: Laws 1, 2 and 22; copyright World Bridge Federation). The catalogue has no duplicate file. Against this file duplicate differs as follows: every deal is scored on its own with no carried part-score, no rubber and no rubber bonus; dealer and vulnerability come from the board number in a 16-board cycle (Law 2), not from games won; a deal that all four pass is not dealt again and scores nothing for either side (Law 22). According to Pagat, a game earns 300 or 500 by vulnerability and a part-score 50 on every deal, and honours are not scored. Those last numbers are from Pagat only: the federation's scoring table (Law 77) was not reached, see "Not checked". The file lists the duplicate laws as `context`, not `official`, because they govern another form.

### Differences found and fixed

- End of the rubber (BRG-5.5). The text said the first side to win two games wins the rubber. Law 74 ends the rubber at two games and gives that side 700 or 500, but the rubber is won by the side with more points in all. The text now says so, gives the two bonus amounts, and states when a side is vulnerable. The encoded effects already did this.
- Honors (BRG-5.6). The text gave no amounts and did not say who scores. Law 81: four of the five trump honors in one hand 100, all five 150, four aces in one hand at no trump 150, and either side may score them (Law 72). The text now says so.
- Sources: read dates added; the duplicate laws moved from `official` to `context`.

### Differences kept

- Scoring numbers live in the engine helper, not in this file. As far as the helper was inspected its rubber numbers match Law 81: 20 a trick in the minors, 30 in the majors, 40 then 30 at no trump, doubled twice and redoubled four times that; 100 below the line for game; 50 or 100 for making a doubled or redoubled contract; slams 500 and 1000, or 750 and 1500 vulnerable; doubled overtricks 100 or 200, redoubled 200 or 400; undertricks 50 each, or 100 each vulnerable; doubled 100, 300, 500 and then 300 more each, or vulnerable 200 and 300 more each; redoubled twice the doubled figure.
- Claims: only the declarer may claim, and a refused claim simply plays on. Laws 69 and 70 also let a defender claim or concede, and make a declarer whose claim is refused play with the hand face up.
- A drawn rubber shares first place. The laws do not say what happens when the totals are equal.
- Irregularities (revokes, calls and leads out of turn, exposed cards) are not modelled. The engine does not let them happen.
- After four passes the next dealer deals by default, which is Law 22. The `passOut` option also offers the same dealer, which is the Chicago rule.

### Cannot be expressed yet

- An unfinished rubber (Law 80): 300 for the only game, 100 for the only part-score. The file has no way to stop a rubber early.
- Honors must be claimed by the players (Law 76). The file scores them from the hands as dealt.

### Not checked

- Law 77 of the duplicate laws (the duplicate scoring table). Only the first part of the federation's document could be read, as far as Law 41, in both the paginated and the later edition; the word-processor file gave no text. The league's own edition of the duplicate laws (https://cdn.acbl.org/wp-content/uploads/2014/01/Laws-of-Duplicate-Bridge.pdf) could be read only as far as Law 72. A scoring leaflet on the league's site (https://web2.acbl.org/documentLibrary/play/InstantScorer.pdf) failed with a client error.
- The laws on irregularities (Laws 10 to 17 and 23 to 68) were not compared, because the file models none of them.

### For the engine

- The engine's reference copy of this file was identical to the catalogue copy before these fixes and needs the same two text changes.
- The engine's `bridge.honors` helper adds the two partners' hands together. Law 81 counts honors only when one player holds them, so four honors split between partners must score nothing.
