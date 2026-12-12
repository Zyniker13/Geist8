# Hearts (hearts.standard)

## Official-rules assessment (2026-12-12)

- Official rules: None. No governing body publishes rules for this game. Pagat names none and a search found none.
- Sources compared:
  - [Pagat: Hearts](https://www.pagat.com/reverse/hearts.html), authoritative, not official, read 2026-12-12. Copyright John McLeod.
  - [Bicycle: Hearts](https://bicyclecards.com/how-to-play/hearts/), authoritative, not official, read 2026-12-12. Copyright Bicycle Cards.
- Usable: yes. Both pages are open on their publishers' sites with no sign-up, payment or terms to accept. We compared facts and wrote our own words. This is our judgment.
- Set aside: nothing.

### Other rulesets of this game

All from the Pagat page unless marked.

- Omnibus Hearts: the jack of diamonds takes 10 points off its taker's score. Our `jackOfDiamonds` option, off by default.
- Black Maria, the British form: usually three players with the two of clubs removed, passing always the same way, the player to the dealer's left leads anything, and hearts may be led at once. Not this file.
- Spot Hearts: hearts count their face value and the queen of spades 25, with a game of about 500. Not this file; `target` does reach 500.
- Cancellation Hearts: six or more players with two packs. Not this file.
- Partnership Hearts. Not this file.
- Three and five players: one or two low cards are removed so the deal comes out even (Pagat and Bicycle). This file is four players only.

### Differences found and fixed

- None in the rules. Sources: the Pagat entry now carries the date read, and Bicycle is added.

### Differences kept

Where the two sources differ, the file follows Bicycle by default and has an option for the other form.

- No penalty cards on the first trick (`noPointsFirstTrick` on): the rule in Bicycle; a variation in Pagat, whose main text has no such limit.
- The queen of spades breaks hearts (`queenBreaksHearts` on): Bicycle lets hearts be led once a heart or the queen has been discarded; in Pagat only a heart does it, with the queen as a variation. Our effect counts any play of the queen, not only a discard.
- Shooting the moon adds 26 to each other player (`moon` set to `addToOthers`): the fixed rule in Bicycle. Pagat's main text lets the shooter choose between that and taking 26 off their own score, which is our `shooterChooses` value.
- A tie for lowest at the end is shared. Pagat mentions playing on until there is one winner, as a variation. Bicycle is silent.
- Passing three cards left, right, across, then none: Pagat. Bicycle mentions the pass without describing it.
- Two of clubs leads, follow suit, hearts not led until broken unless the leader holds nothing else, 1 per heart and 13 for the queen, game to 100, lowest score wins: both sources agree with the file.
- First dealer at random. Neither source says.

### Cannot be expressed yet

- Nothing.

### Not checked

- Nothing.

### House example

- `hearts.house-example.house.json` extends `hearts.standard@^1.0` and sets `jackOfDiamonds`, `passSchedule` and `target` to values the base still allows. It needs no change for 1.0.1.

### Engine copy

- The engine's plan holds the same two files. They were identical before this change; the base needs the same edit to `sources` and `version`.
