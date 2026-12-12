# Cribbage, six-card (cribbage.six-card)

## Official-rules assessment (2026-12-12)

- Official rules: American Cribbage Congress, "Cribbage Tournament Rules", 2025 edition. The congress is the body that sanctions tournament cribbage in North America. The document carries a 2025 copyright notice in the name of the congress.
- Sources compared:
  - [ACC tournament rules 2025](https://cribbage.org/NewSite/rules/rulebook_2025.pdf), official, read 2026-12-12.
  - [Pagat: Six Card Cribbage](https://www.pagat.com/adders/crib6.html), authoritative, not official, read 2026-12-12. Copyright John McLeod.
  - [Bicycle: Cribbage](https://bicyclecards.com/how-to-play/cribbage), authoritative, not official, read 2026-12-12. Copyright Bicycle Cards.
  - [Wikipedia: Cribbage](https://en.wikipedia.org/wiki/Cribbage), cross-check for the skunk lines only, read 2026-12-12.
- Usable: yes. The rulebook is an open file on the congress's own site, with no sign-up, payment or terms to accept. We compared facts and wrote our own words. This is our judgment.
- Set aside: nothing.

### Other rulesets of this game

- The ACC rulebook is the only code from a governing body that was found. It covers the two-player six-card game to 121 only.
- Stake conventions outside the ACC code: Pagat and Bicycle both describe a lurch or double skunk for a loser short of 61, worth more than a skunk. The ACC book does not define a double skunk, and neither does this file.
- A short game to 61 is named by Bicycle as a variation. The ACC book has no 61 game. This file offers it as the `target` option.
- Pagat also reports a game to 91 played around Manchester. Not in this file.

### Differences found and fixed

- CRB-6.2, text only. It gave the skunk line for the 121 game alone ("fails to pass 90"), while the encoded effect also has a line for the 61 game. The text now states both lines: 90 or fewer in a game to 121 (a loss by 31 or more, ACC rule 1.6), and 45 or fewer in a game to 61. The old wording for 121 was correct; the numbers in the effect did not change.
- Sources: the ACC and Pagat entries now carry the date read, and Bicycle is added.

### Differences kept

- Game to 61 (option): not in the ACC code; a variation in Bicycle. Default stays 121.
- Skunk line of 45 in a game to 61: no source read gives a skunk line for the short game. The number is the three-quarter mark by analogy with 90 of 121. Needs a decision or a source.
- Skunk has no scoring effect here, only an event. The ACC book records a skunk win as 3 on the scorecard and a plain win as 2 (rule 12.1); the file has no match scoring to carry that.
- Muggins is off by default, as in the ACC code, where it is in force only when the organizer announces it (rule 10.1). Here it applies only to the show, and only matters when players count their own hands. The ACC version also covers points missed in the play.
- Hands are counted automatically by default (`manualCounting` off). Under every source the players count their own hands.
- His heels is pegged automatically. Under ACC rule 6.3 the dealer loses the two points by playing a card before pegging them.
- The deal is one packet of six. The ACC book deals one card at a time, starting with the non-dealer. No effect on play.
- First dealer by low cut, deal alternating within a game: matches ACC rules 3.2 and 1.5.
- Starter cut leaves at least four cards (`minCutDepth` 4): matches ACC rule 3.1, which asks for four above and four below.
- Who deals first in the next game of a match is not modelled. The sources differ: Pagat gives it to the opponent of the first dealer, Bicycle to the loser, and the ACC book does not fix it.

### Cannot be expressed yet

- The ACC penalty code: misdeals, false counts, pegging too many or too few holes, exposed cards, and the points muggins does not cover.
- The duty to peg out and the related reminders.

### Not checked

- A skunk line for the 61 game: not given by the ACC book, Pagat, Bicycle or Wikipedia.

### Engine copy

- The engine's plan holds the same file. It was identical before this change and needs the same edit to CRB-6.2 and to `sources`.
