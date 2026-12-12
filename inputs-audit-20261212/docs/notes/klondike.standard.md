# Klondike (klondike.standard)

- Rule source: [Wikipedia: Klondike (solitaire)](https://en.wikipedia.org/wiki/Klondike_(solitaire)), read 2026-12-12. The rule page the earlier file cited does not exist.
- Mechanic family: `deal`, `turn-play`.

## Variant choices

- Turning one or three cards and one, three or unlimited times through the stock are options. The source lists these combinations and names none of them as the standard; the defaults keep the earlier file's draw of three with unlimited passes.
- Cards are not moved back from a foundation to a column.

## Inferred or simplified

- Each column is two zones, a hidden one for the face-down cards and a public one for the face-up cards, and the top hidden card is turned over as soon as the public part is empty.
- The player ends a lost game with the give-up action; the format has no test for "no moves left".
- Nothing here has been run. The Parlor engine is not in this repository.

## Official-rules assessment (2026-12-12)

- Official rules: None. No governing body publishes rules for this game.
- Sources compared (all authoritative, not official, all read 2026-12-12):
  - [Wikipedia: Klondike (solitaire)](https://en.wikipedia.org/wiki/Klondike_(solitaire)), an encyclopedia article; text under a Creative Commons share-alike licence.
  - [Bicycle: Klondike](https://bicyclecards.com/rules/klondike), a card maker's rules page; marked © 2026 Bicycle Cards, all rights reserved.
  - [Denexa Games: Klondike](https://www.denexa.com/blog/klondike/), a card maker's rules page; marked © 2012-2026 Denexa Games, all rights reserved.
- Usable: yes, in our judgment. Each page is read freely on its publisher's own site with no sign-up, payment or terms to accept. Only facts were compared; the rule texts are our own words.
- Set aside: the help pages and scoring tables of computer versions. They are a software company's product, not rules of the game, and their scoring is not copied here. Pagat has no rule page for Klondike, only a solitaire index.

### Other rulesets of this game

Klondike has no single standard for the stock. The named forms, and where each is found:

- Turn three, unlimited times through the stock: Wikipedia (which treats it as the most common form). Bicycle also turns three and says nothing about how many times. This is our default.
- Turn three, three times through: Wikipedia. Option values `draw` 3, `passes` 3.
- Turn one, unlimited times through: Denexa's main rule, and Wikipedia. Option values `draw` 1, `passes` unlimited.
- Turn one, three times through: Wikipedia; Denexa gives three passes as the usual limit when a limit is played. Option values `draw` 1, `passes` 3.
- Turn one, once through: Wikipedia. Option values `draw` 1, `passes` 1.

All five can be chosen with the two options. Layout, building, the king-only rule for an empty column and the winning condition are the same in all three sources and in our file.

### Differences found and fixed

- No rule differed from all the sources. The source list now names the three pages that were read; the version is 2.0.1.

### Differences kept

- Moving part of a face-up run: allowed here, as Wikipedia has it. Bicycle requires all the face-up cards of a column to move together.
- The default of turning three with unlimited passes: no source names a standard, so the default follows the form Wikipedia calls most common.
- The options also allow turning three with a single pass, which no source names.
- Cards are not moved back from a foundation to a column. None of the three rule descriptions provides for it.
- A lost game ends by giving up. The sources say the game is lost when no useful move is left; the format has no test for that.

### Cannot be expressed yet

Nothing.

### Not checked

Nothing.
