# FreeCell (freecell.standard)

- Rule source: [Wikipedia: FreeCell](https://en.wikipedia.org/wiki/FreeCell), read 2026-12-12. The rule page the earlier file cited does not exist.
- Mechanic family: `deal`, `turn-play`.

## Variant choices

- Eight columns, four cells, four foundations. The earlier option for the number of cells is gone, because the cells are zones and an option cannot add or remove a zone.
- A run may be moved in one step up to the usual limit of (empty cells + 1) doubled for each empty column.

## Inferred or simplified

- The player ends a lost game with the give-up action; the format has no test for "no moves left".
- `adjacent(list)` is expected to give each pair of neighbouring cards, the one nearer the bottom first.
- Nothing here has been run. The Parlor engine is not in this repository.

## Official-rules assessment (2026-12-12)

- Official rules: None. No governing body publishes rules for this game. It began as a computer game (Paul Alfille, 1978) and its rules are known from descriptions of it.
- Sources compared (both authoritative, not official, both read 2026-12-12):
  - [Wikipedia: FreeCell](https://en.wikipedia.org/wiki/FreeCell), an encyclopedia article; text under a Creative Commons share-alike licence.
  - [Solitaire Laboratory: FreeCell FAQ](https://solitairelaboratory.com/fcfaq.html) by Michael Keller, the site the catalogue names for solitaire. The page allows free linking and asks that its content not be copied; no formal copyright line was seen in the parts read.
- Usable: yes, in our judgment. Both are read freely on their publishers' own sites with no sign-up, payment or terms to accept. Only facts were compared.
- Set aside: the help page of the best-known computer version. It is a software company's product, not rules of the game. The FAQ notes that this product limits run moves across several empty columns more tightly than the rules do; we follow the rules, not the product.

### Other rulesets of this game

- The standard game is eight columns and four cells, and that is our file. The sources name other sizes of the same game (different numbers of columns and cells), a king-only rule for empty columns, a relaxed form with unlimited run moves, and Baker's Game, which builds in suit. None of these is our file and none is in the catalogue.

### Differences found and fixed

- No rule differed from the sources. The source list now names both pages; the version is 2.0.1.

### Differences kept

- A run is moved in one step when it could have been moved one card at a time: at most (empty cells + 1), doubled for each empty column, not counting the column moved to. The FAQ gives exactly this limit and Wikipedia gives the same doubling rule, so the run move is derived, not unlimited.
- Any card may go to an empty column, as both sources say.
- Cards do not come back from the foundations. The FAQ treats moving them back as an extra that some programs offer; Wikipedia does not provide for it.
- A lost game ends by giving up.

### Cannot be expressed yet

Nothing.

### Not checked

Nothing.
