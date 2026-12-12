# President (president.standard)

- Rule source: [Pagat: President](https://www.pagat.com/climbing/president.html), read 2026-12-12.
- Mechanic family: `deal`, `turn-play` (card exchange, then play), `score`.

## Variant choices

- The basic game: singles and sets of equal rank, a higher rank needed to beat, passing always allowed, no jokers and no special twos beyond being the highest rank.
- One card is exchanged between Scum and President from the second deal on.
- Scoring of two points and one point to a target of 11, which the rule page gives as an option.

## Inferred or simplified

- Players keep their seats and the deal passes to the left. Seat changes by title, and the Scum dealing, are not expressed.
- The `nextActive(seat)` used here returns the given seat if it still holds cards and otherwise the next one that does.
- Nothing here has been run. The Parlor engine is not in this repository.

## Official-rules assessment (2026-12-12)

- Official rules: None. No governing body publishes rules for this game. One search for an association or tournament rules found none. The search did show a Japanese federation for the related game Daifugo; that is a different game with its own rules and was not read.
- Sources compared:
  - [Pagat: President](https://www.pagat.com/climbing/president.html), authoritative, not official, read 2026-12-12. Copyright notice names John McLeod, 1996 to 2025.
  - [Bicycle: Presidents](https://bicyclecards.com/how-to-play/presidents), card maker's rules, authoritative, not official, read 2026-12-12. Footer claims copyright for Bicycle Cards, 2026, all rights reserved.
  - [Wikipedia: President (card game)](https://en.wikipedia.org/wiki/President_(card_game)), general reference, not official, read 2026-12-12. Licence notice not captured in this reading.
- Usable: yes. Each source is read freely on its publisher's own site with no sign-up, payment or terms to accept. Only facts were compared; no wording was copied. This is our judgment.
- Set aside: the rules of the Japanese Daifugo federation, because Daifugo is a different game.

### Other rulesets of this game

- Pagat's basic game: this file follows it.
- Bicycle's page gives the same play (single cards or equal sets, a higher play of the same size, free passing, the last player to play leads) but no card ranking, exchange or scoring. Nothing in it contradicts the file. It allows three players; the file starts at four as Pagat does.
- Wikipedia's main form uses 54 cards with jokers highest, twos that clear the table, and no lead of a two. Pagat lists jokers and clearing twos as variations. Not modelled.
- Exchanges of two cards between President and Scum and one between the next ranks: a variation on the Pagat page. Not modelled.

### Differences found and fixed

- None. Only the second and third sources were added to the file's source list.

### Differences kept

- Players keep their seats and the deal passes to the left. Pagat has the players sit in order of rank and the Scum deal. Simplification.
- Scoring of two points and one point to a target of 11 is offered by Pagat for those who keep score; it is the file's way of ending a match. Variant choice.
- One card is exchanged, between Scum and President only. This is Pagat's basic game and Wikipedia's standard exchange.

### Cannot be expressed yet

- Seating by rank and the Scum dealing: the only `dealerRotation` values in use are `left` and `none`, and no name exists for a dealer chosen by the last result or for changing seats.

### Not checked

- Nothing was run.
