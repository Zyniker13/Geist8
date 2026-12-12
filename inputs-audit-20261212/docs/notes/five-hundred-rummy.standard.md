# 500 Rum (five-hundred-rummy.standard)

- Rule source: [Pagat: 500 Rum](https://www.pagat.com/rummy/500rum.html), read 2026-12-12.
- Mechanic family: `deal`, `turn-play`, `score`.

## Variant choices

- Played without jokers, which the rule page lists as a variation. The standard game uses two jokers, and a joker cannot be put in a deck in this format.
- Two to four players with one pack.
- The call of "Rummy!" on a discard that could have been melded is left out, which the rule page also lists as a variation.

## Inferred or simplified

- A card laid off on another player's meld joins that meld on the table. Its value is still credited to the player who laid it off, through a running total, so the scores match the rule that such cards stay with their owner.
- An ace counts one only when the meld it joins is a low sequence at the moment it is laid.
- Nothing here has been run. The Parlor engine is not in this repository.

## Official-rules assessment (2026-12-12)

- Official rules: None. No governing body publishes rules for this game.
- Sources compared:
  - [Pagat: 500 Rum](https://www.pagat.com/rummy/500rum.html), authoritative, not official, read 2026-12-12. Copyright John McLeod, 1996 to 2024.
  - [Bicycle: 500 Rum](https://bicyclecards.com/rules/500-rum), authoritative, not official, read 2026-12-12. Copyright Bicycle Cards, all rights reserved.
- Usable: yes, both, in our judgment. Free to read on the publisher's own site with no sign-up, payment or terms to accept.
- Set aside: nothing.

### Other rulesets of this game

- Pagat's form: 52 cards and two wild jokers, two packs for five or more players, the top discard may be taken freely, a call of "Rummy!" on a meldable discard. Our file follows this form apart from the jokers, the call and the larger tables.
- Bicycle's form: 52 cards with no jokers, and any card taken from the discard pile, the top one included, must be melded or laid off at once. Our file matches it on the pack and differs on the top discard. Pagat lists the stricter discard rule as a variation.
- The five, ten, fifteen card values and the other variations on the Pagat page, and the longer games (1500, 2500, 5000) it points to: named only.

### Differences found and fixed

- None in the rules. Checked and in agreement with both sources: seven cards each, thirteen for two; taking a deeper discard only to meld it at once, with every card above it; ace high or low but not round the corner; cards laid off score for the player who laid them; card values (Pagat: ace 15, or 1 in a run with the two and three; pictures 10; others face value); hand cards subtracted; game at 500 with the highest score winning; a tie played off (Pagat).
- The Bicycle page is added to the source list and the version raised to 2.0.1.

### Differences kept

- No jokers: a variation on Pagat, the rule on Bicycle.
- The top discard may be taken without melding it (Pagat's rule; Bicycle requires it to be used).
- No call of "Rummy!". Pagat has the call in its main rules and lists playing without it as a variation; Bicycle does not mention it.
- Two to four players with one pack. Pagat allows more with a second pack.

### Cannot be expressed yet

- Jokers as wild cards (see the decisions on joker wild cards).
- The out-of-turn call of "Rummy!": the turn mechanic has no action for a player who is not on turn.

### Not checked

nothing
