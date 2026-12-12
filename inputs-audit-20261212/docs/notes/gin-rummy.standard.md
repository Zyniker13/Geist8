# Gin Rummy (gin-rummy.standard)

- Rule source: [Pagat: Gin Rummy](https://www.pagat.com/rummy/ginrummy.html), read 2026-12-12.
- Mechanic family: `deal`, `turn-play`, `score`.

## Variant choices

- Knock at ten or less, gin bonus 20, undercut bonus 10, game 100, game bonus 100 or 200, 20 for each deal won. These are the figures on the rule page.
- The players deal in turn. On the rule page the winner of a deal deals the next, and dealing in turn is given as a variation; the format has no way to make the next dealer depend on the result.

## Inferred or simplified

- After a void deal the deal passes on like any other. On the rule page the same dealer deals again.
- Hands are arranged into sets and runs by the engine through `gin.deadwood` and `gin.deadwoodAgainst`, which are expected to find the lowest count, the second one after laying off on the knocker's melds. At the table each player arranges their own cards.
- Nothing here has been run. The Parlor engine is not in this repository.

## Official-rules assessment (2026-12-12)

- Official rules: For the classic game this file encodes, none. No governing body publishes rules for 100-point gin with box and game bonuses. The one body found, the Gin Rummy Association (GRA), publishes rules for its own tournaments (undated web page, singles and partnership sections), and they describe a different form: see below.
- Sources compared:
  - [Pagat: Gin Rummy](https://www.pagat.com/rummy/ginrummy.html), authoritative, not official, read 2026-12-12. Copyright John McLeod, 1996 to 2024.
  - [Bicycle: Gin Rummy](https://bicyclecards.com/rules/gin-rummy), authoritative, not official, read 2026-12-12. Copyright Bicycle Cards, all rights reserved.
  - [Gin Rummy Association: tournament rules](https://wsogr.com/gra-rules/), official for GRA tournaments, read 2026-12-12. Copyright the Gin Rummy Association, 2003 to 2026, all rights reserved.
- Usable: yes, all three, in our judgment. Each is free to read on its publisher's own site with no sign-up, payment or terms to accept. Only facts were compared; no wording was taken.
- Set aside: nothing.

### Other rulesets of this game

- Classic gin (this file). Pagat and Bicycle agree on every figure the file uses: ten cards each and an upcard, ace low, knock at ten or less, gin bonus 20, undercut bonus 10 with a tie going to the opponent, game at 100, game bonus 100, 20 for each deal won, and a further 100 when the loser scored nothing (Pagat states this as a game bonus of 200). The file follows this form.
- GRA tournament gin, [GRA rules](https://wsogr.com/gra-rules/). A knock-card game: the value of the upcard is the highest count a player may knock with, and an ace means the hand is played for gin only. A player may take the top discard and throw the same card back, and the opponent may then take it only to knock. Play runs to the fiftieth card and either player may act on it; the page does not say what follows if neither does. The partnership section gives games of 250 points with no bonus for boxes, shutouts or spades, and the association's event page gives singles games of 200 points. The rules page states no figure for the gin or undercut bonus and does not say who deals next in singles. Our file differs on every one of these points and does not claim to follow this form. The `knockLimit` option is a fixed number and cannot follow the upcard.
- Oklahoma gin, described in the variations of the [Pagat page](https://www.pagat.com/rummy/ginrummy.html): the upcard sets the knock limit, a spade upcard doubles the deal, game is 150. Named only; not assessed.
- Gin bonus 25 with undercut 20, or gin, undercut and box all 25: listed as variations on the Pagat page. The `ginBonus` option reaches 25; the undercut and box figures are fixed in the file.

### Differences found and fixed

- End of game, ties. The file ranked the players by final total and declared a tie impossible. Totals can be equal, because the box points of the player who did not reach game can make up the game bonus, and on the Pagat page settlement is by the difference of the two totals. `end.ties` is now `shared`. No rule text changed.
- Source list: the GRA rules and the Bicycle page are added. Version raised to 2.0.1.

### Differences kept

- The knocking discard is placed face up like any other; both sources have it placed face down. Display only.
- Both players' cards are arranged by the engine helpers for the lowest count; at the table each player arranges their own.
- Big gin (gin with all eleven cards) is in neither Pagat's nor Bicycle's rules and is not in the file.

### Cannot be expressed yet

- The winner of a deal deals the next one (Pagat and Bicycle). The format knows only `left` and `alternate` for the next dealer, so the file alternates, which Pagat lists as a variation.
- After a void deal the same dealer deals again (Pagat). The file passes the deal on.

### Not checked

- The GRA rules as a PDF on the association's tournament site (ginrummytournaments.com): the site returned an error for the document, and its home page came back empty. The web page of the same rules on wsogr.com was read instead. The figures GRA uses for the gin and undercut bonuses were therefore not seen.
