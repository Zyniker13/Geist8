# Cassino (cassino.standard)

- Rule source: [Pagat: Casino](https://www.pagat.com/fishing/casino.html), read 2026-12-12.
- Mechanic family: `deal`, `turn-play`, `score`.

## Variant choices

- The basic two-player game: single and multiple builds, a picture card captures one matching picture card, no points for sweeps unless the option is switched on, game at 21.
- Each player is dealt four cards at a time rather than two and two.

## Inferred or simplified

- Builds are groups in their own zone with a value, an owner (the player who made or last added to the build) and a mark for multiple builds; see `docs/mechanics/turn-play.md` for groups.
- `cassino.partitions(cards, value)` is expected to say whether the cards can be split into sets that each add up to the value; an empty list passes.
- A capture need not take everything it could.
- The rule that you may not leave yourself without a card for your own build is checked through `covered`.
- Nothing here has been run. The Parlor engine is not in this repository.

## Official-rules assessment (2026-12-12)

- Official rules: None. No governing body publishes rules for this game.
- Sources compared:
  - [Pagat: Casino](https://www.pagat.com/fishing/casino.html), authoritative, not official, read 2026-12-12. Copyright notice names its author, 1996 to 2026.
  - [Wikipedia: Cassino (card game)](https://en.wikipedia.org/wiki/Cassino_(card_game)), independent secondary, not official, read 2026-12-12. Text under a free licence. Its worked rules are historical: the English two-player rules of 1792 and the American rules of 1867 that added building.
- Usable: yes, in our judgment. Both are free to read on their publishers' sites with no sign-up, payment or terms. Only facts were compared; the wording is ours.
- Set aside: nothing was set aside on usability grounds. The card maker's page was wanted as the second source but could not be read (see Not checked).

### Other rulesets of this game

- Pagat variations, none in our file except the sweep option: looser building rules, a point for each sweep, game at 11 or 50, two for cards and one for the last capture, counting out in a fixed order, Spade Casino, and the related Royal, African, Nordic and Kryp Casino.
- The 1792 rules in Wikipedia have no builds, score a point for each sweep, play to 11 and score the difference between the two totals. The 1867 rules make each deal a game. Our file is the modern game on Pagat, not either of these.

### Differences found and fixed

- No rule differed from Pagat's main rules. Checked: four cards each and four to the table, later rounds of four with none to the table; a court card takes one matching court card only; a number card takes matching cards and sets, each table card in one set; single and multiple builds, a hand card in every build, a capturing card held; a single build raised from the hand, table cards joining only as sets of the new value; a multiple build fixed in value; no trailing while your build is on the table; the last capturer takes what is left, which is not a sweep; 3 for cards, 1 for spades, 2 for the ten of diamonds, 1 for the two of spades, 1 for each ace, 11 in all; ties in cards or spades score for nobody; game at 21, higher score wins, level scores play on.
- `sources` now also lists the Wikipedia article as secondary.

### Differences kept

- Sweeps score nothing unless the option is on. Pagat's main rules leave them out and list the point as a variation many people play; the scoring table in Wikipedia includes it. Variant choice, worth a decision on the default.
- Game at 21 (Pagat). Wikipedia's older rules play to 11 or treat each deal as a game.
- Cards are dealt four at a time; Pagat says two at a time is traditional.
- The dealer's announcement of the last round is not modelled.
- A capture need not take everything it could. Pagat does not require it.

### Cannot be expressed yet

nothing

### Not checked

- The card maker's page: `bicyclecards.com/how-to-play/cassino` failed with a client error, and a search of that site returned no cassino page.
- Whether `cassino.partitions` behaves as the note above expects; its code is in the engine.
