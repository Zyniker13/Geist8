# Skat (skat.standard)

- Rule sources: the [International Skat Order, edition of November 2022](https://dskv.de/app/uploads/sites/43/2022/11/ISkO-2022.pdf) (official) and [Pagat: Skat](https://www.pagat.com/schafkopf/skat.html), both read 2026-12-12.
- Mechanic family: `deal`, `turn-play` (bidding, pick up or hand, declaring), `exchange.kitty`, `trick-play`, `score`.

## Variant choices

- Standard bidding in which middlehand bids to forehand and rearhand to the survivor, written as a small state machine in `turn-play`.
- Suit, grand and null games with hand, schneider, schwarz and ouvert as the rule page gives them. No Ramsch, no Kontra, no Bock rounds.
- Trumps are modelled as one virtual suit `T` through `suitOf`, so jacks never count as cards of their own suit.

## Inferred or simplified

- The session length is an option with a default of 36 deals. The Skat Order does not fix a number; the Pagat page reports 36 deals as the length of a tournament session at a table of three.
- A null game is played to the end even after the declarer takes a trick. At the table play stops there; the result is the same.
- A deal that is passed in counts toward the number of deals. The Skat Order treats a passed-in deal as a valid game (3.2.19).
- Matadors are worked out from the declarer's ten cards plus the two skat cards before the first lead.
- Nothing here has been run. The Parlor engine is not in this repository.

## Official-rules assessment (2026-12-12)

- Official rules: International Skat Order (Internationale Skatordnung, ISkO), edition of November 2022, issued by the International Skat Court and published jointly by the German Skat Association (DSkV) and the International Skat Players Association (ISPA-World). The same file carries the tournament regulations (Skatwettspielordnung) and an explanatory appendix.
- Sources compared:
  - https://dskv.de/app/uploads/sites/43/2022/11/ISkO-2022.pdf, official, read 2026-12-12 (German; linked from https://skatgericht.dskv.de/internationale-skatordnung/, also read).
  - https://www.pagat.com/schafkopf/skat.html, authoritative, not official, read 2026-12-12.
- Usable: yes, in our judgment. The document is freely readable on the association's own site with no sign-up, payment or terms to accept. It carries a notice that reprinting, even in part, needs the permission of both associations; nothing is reproduced here, only facts are compared.
- Set aside: nothing. No English edition was found on an official site: an older link to one on the players' association site now leads to its home page, which links no rules document.

### Other rulesets of this game

- Tournament scoring (commonly called the extended Seeger-Fabian system, a name neither source read uses): Skatwettspielordnung 6.3.1 in the same file, and the Pagat page. On top of the game points the declarer gets 50 for each game won and loses 50 for each game lost, and each opponent gets 40 at a table of three (30 at a table of four) for each game the declarer loses. Our file scores game points only and does not model this.
- Table of four with the dealer sitting out (ISkO 3.2.7): not modelled; the file is for three players.
- Older and regional forms described on the Pagat page and its linked pages, none of them part of the Skat Order: Ramsch, Kontra and Rekontra, Bock rounds, Schenken, Spitze, playing with a pot, North American (Texas) Skat and Tournee Skat. The Skat Order mentions none of these. Our file offers none of them. Before 1999 a lost hand game was not doubled; the file follows the current rule.

### Differences found and fixed

- Failed announcements (SKT-6.2, `multiplier()`): the file counted the factors for schneider and schwarz only when they were actually reached, so a declarer who announced schneider, schwarz or ouvert and failed lost too little (a failed grand ouvert was short by one or two factors). Now every factor up to the announced level counts whether or not it was reached, and none counts twice when the declarer is the side made schneider. Source: ISkO 2.5.7 and 2.5.8; the Pagat page says the same.
- Sources: the official document is now linked directly with the date it was read.

### Differences kept

- Rule by rule the rest agrees with the Skat Order: 32 cards and their values (1.2), trump and null orders (2.2), matadors with the skat counted (2.3), base values 9, 10, 11, 12 and 24 (2.4.1), null values 23, 35, 46 and 59 (2.4.2), the list of levels (2.5.1), 61 points to win with the skat counted for the declarer (2.5.4), schneider at 30 or fewer and schwarz at no trick for either side (2.5.5, 2.5.6), lost games counted double, hand games included (2.5.11), the deal in packets of three, skat, four, three (3.2.6), bidding from 18 to 264 with middlehand bidding to forehand first (3.3), forehand's right to play when the other two pass and the throw-in when all pass (3.3.6, 3.3.7), overbid games valued at the lowest multiple of the base value that reaches the bid (3.6.1, 3.6.3), forehand's first lead, following suit with no duty to trump or to beat (4.1, 4.2). Every number in the bid list is a possible game value and none is missing.
- Null ouvert after picking up the skat (46) is allowed, as the table of games in ISkO 2.1.2 and the Pagat page have it. One passage of the appendix reads as if every open game were a hand game; the table and the separate values for null ouvert and null ouvert hand decide it.
- A null that would be worth less than the bid is not offered to the declarer. Under ISkO 3.6.2 such a declarer loses a suit or grand game instead; the file reaches the same end by offering only suit and grand.
- Games are played to the end. Conceding, claiming and the consequences of irregularities (ISkO 4.1.3 to 4.1.6, 4.4, 3.5.6) are not modelled.
- Session length defaults to 36 deals, which is tournament practice at a table of three as the Pagat page reports it; the part of the official file read does not state a number.

### Cannot be expressed yet

nothing

### Not checked

- The number of deals in a tournament series was not found in the official file; the 36 comes from the Pagat page only.
- No English edition of the Skat Order was read. The old address on the players' association site (ispaworld.info) redirected to the association's new home page, which had no link to the rules.
