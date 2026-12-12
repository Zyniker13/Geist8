# Spider (spider.standard)

- Rule sources: [Wikipedia: Spider (solitaire)](https://en.wikipedia.org/wiki/Spider_(solitaire)), [Solitaire Laboratory: Spider](https://solitairelaboratory.com/spider.html) and [Bicycle: Spider Solitaire](https://bicyclecards.com/rules/spider-solitaire), read 2026-12-12. The rule page the earlier file cited does not exist.
- Mechanic family: `deal`, `turn-play`.

## Variant choices

- The present-day layout: 54 cards in ten columns (six in the first four, five in the others) and a stock of 50, which gives five full deals. The older layout of ten columns of five with a stock of 54 and a last deal of four cards is left for a variant.
- Four suits. The earlier option for one or two suits is gone, because an option cannot change the cards in the deck.

## Inferred or simplified

- Each column is two zones, as in Klondike, and a complete run is removed as soon as it lies at the end of a column.
- The player ends a lost game with the give-up action.
- Nothing here has been run. The Parlor engine is not in this repository.

## Official-rules assessment (2026-12-12)

- Official rules: None. No governing body publishes rules for this game.
- Sources compared (all authoritative, not official, all read 2026-12-12):
  - [Wikipedia: Spider (solitaire)](https://en.wikipedia.org/wiki/Spider_(solitaire)), an encyclopedia article; text under a Creative Commons share-alike licence.
  - [Solitaire Laboratory: Questions about Spider and its strategy](https://solitairelaboratory.com/spider.html) by Michael Keller; marked © 2024, all rights reserved.
  - [Bicycle: Spider Solitaire](https://bicyclecards.com/rules/spider-solitaire), a card maker's rules page; marked © 2026 Bicycle Cards, all rights reserved.
- Usable: yes, in our judgment. Each page is read freely on its publisher's own site with no sign-up, payment or terms to accept. Only facts were compared.
- Set aside: the help pages and scoring of computer versions. They are software products, not rules of the game, and their scoring is not copied here.

### Other rulesets of this game

- Present-day layout, 54 cards dealt and 50 in the stock: Wikipedia, and Solitaire Laboratory, which dates it to a 1949 book and calls it the most common. Our file now follows it.
- Older layout, ten columns of five and 54 in the stock, the last deal being four cards: Bicycle, and Solitaire Laboratory, which finds it in descriptions from 1937 and 1945. Our file followed this one until this assessment. It differs from our file only in the deal.
- One-suit and two-suit forms: Solitaire Laboratory and Wikipedia describe them as forms found in computer versions, played with 104 cards made up of one suit or of two. The rules of play are the same. They are not in our file; see below.
- Relaxed Spider (a deal from the stock is allowed with an empty column) and Spiderette (one pack, a Klondike layout) are named by Wikipedia. Neither is our file.

### Differences found and fixed

- SP-1.1 and the deal: the file dealt ten columns of five and kept 54 cards in the stock. It now deals 54 cards, six to each of the first four columns and five to the others, and keeps 50. Two of the three sources give this as the game as it is played today and the third gives the older layout, so a file named standard follows the two.
- SP-3.1: the sentence about a last deal of four cards is gone; the stock now gives five full deals.
- Source list: the Bicycle address listed before was not the page that opens; the list now names the three pages that were read. The version is 2.0.1.

### Differences kept

- Every column must hold a card before a deal from the stock. All three sources have this rule. Solitaire Laboratory points out that it can block the end of a game when fewer than ten cards are left in the columns; the file keeps the rule as the sources give it.
- A complete run is removed as soon as it is formed. Solitaire Laboratory says a complete suit can be removed, and Bicycle says it is lifted off; neither says whether the player may leave it in place. The file removes it at once.
- Any card or movable run may fill an empty column, as Bicycle and Solitaire Laboratory say. Wikipedia gives no rule for it.
- A lost game ends by giving up.

### Cannot be expressed yet

- One-suit and two-suit forms. They need a pack of 104 cards made of one or two suits. An option cannot change the cards of the pack, and no example or mechanic page shows a pack built that way, so they would each need a ruleset of their own.

### Not checked

Nothing.
