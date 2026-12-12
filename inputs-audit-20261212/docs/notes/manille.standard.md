# Manille (manille.standard)

- Rule source: [Pagat: Manillen](https://www.pagat.com/manille/manillen.html), read 2026-12-12, with [Wikipedia: Manille](https://en.wikipedia.org/wiki/Manille), read 2026-12-12, for the family.
- Mechanic family: `deal`, `auction.rounds` (naming trump, then doubling), `trick-play`, `score`.

## Variant choices

- The partnership game in which the dealer names trump or no trumps after looking at their cards, and the other side may double and the dealer's side redouble. A deal without trumps cannot be redoubled.
- Tens are the highest cards. A player must beat an opponent's winning card when able, and may not undertrump.
- The side with more than 30 of the 60 card points scores the excess, doubled for no trumps and for each double. A 30 to 30 deal carries a double to the next deal. Game is 101 by default.

## Inferred or simplified

- This is the Belgian form documented on the rule page read. The French form, in which each trick also counts a point, is described in the assessment below and is not offered.
- The catalogue file lists a candidate named Manillen for the same family; it should point at this ruleset or be dropped when both land.
- Naming trump and doubling are written as two short auctions with one decision each.
- The first dealer is found by a high cut.
- Nothing here has been run. The Parlor engine is not in this repository.

## Official-rules assessment (2026-12-12)

- Official rules: for tournament play only. The International World Whist Association (IWWA, a Belgian association that calls itself a federation and publishes regulations for whist, Manillen and related games) publishes "Specifiek reglement voor Manillen", version 3 of 25 August 2026, in Dutch. It is a tournament rulebook: tables play sets of twelve deals and there is no target score. No body publishes rules for the social game played to 101, and no French or Catalan federation for Manille was found.
- Sources compared:
  - https://www.whistiwwa.com/_files/ugd/e6fad6_640827b47e49490caf697e82079a8e81.pdf, official for tournament play, read 2026-12-12 (linked from https://www.whistiwwa.com/reglementen-tornooien, also read). An earlier French edition, version 2 of 15 January 2023, at https://www.whistiwwa.com/_files/ugd/d0d088_d87c06c4fee345b6bafd2110c8ee4620.pdf was read as well and says the same on every point below.
  - https://www.pagat.com/manille/manillen.html, authoritative, not official, read 2026-12-12.
  - https://www.whisthub.com/manille/rules, authoritative, not official (rules of an online card room), read 2026-12-12.
  - https://en.wikipedia.org/wiki/Manille, secondary, read 2026-12-12.
  - https://www.regles-du-jeu.net/regles-de-la-manille/, context for the French form, read 2026-12-12.
- Usable: yes, in our judgment. All are freely readable on their publishers' own sites with no sign-up, payment or terms to accept. The association's documents carry no copyright notice of their own; its site carries a general copyright line. Nothing is reproduced here, only facts are compared.
- Set aside: nothing.

### Other rulesets of this game

- Social game to 101 (Pagat, Whisthub): the form the file follows. Dealer names trump or no trumps, the other side may double and the dealer's side redouble, the side over 30 scores the excess, a 30 to 30 deal doubles the next one, first to 101 wins a game. The two sources differ on two points: Pagat doubles the score of a side that takes every trick and Whisthub does not; Pagat allows doubling to go on in theory and names a limit as a variation, Whisthub never lets a deal count more than four times.
- Tournament game (IWWA rulebook): same cards, deal, choice of trump, doubling and rules of play. It differs from the file in three ways: a 30 to 30 deal does not double the next one; play is a fixed number of deals in sets of twelve with the total deciding, not a race to 101; the three other players may not look at their cards until the dealer has named the game. It also has penalties for misdeals and revokes.
- French Manille (Règles du Jeu page): played anticlockwise, the dealer or the dealer's partner names trump, each trick adds one point so a deal holds 68, a side needs 35 and scores what it has over 34, and game is 50, 100 or 150. Not offered. Wikipedia's account of the game has the dealer name trump or pass the choice to their partner, and gives 101 as the target with 12 or 50 deals as alternatives.
- Related games with their own names and rules, not forms of this ruleset: Botifarra (Catalonia), Malilla (Mexico), Mariglia (Sardinia), all listed on Pagat's Manille group page.

### Differences found and fixed

- Redoubling at no trumps (MAN-2.2, MAN-4.1, the `redouble` call): the file let the dealer's side redouble a doubled deal without trumps, so such a deal could count eight times. A deal without trumps can no longer be redoubled, so naming and doubling never multiply a deal by more than four. Source: IWWA rulebook, section on doubling; Whisthub says the same; Pagat names a limit of four as a variation.
- MAN-4.1 now says outright that a side taking every trick scores 30 times the multiplier and no more, as the effects already worked. Source: IWWA rulebook; Whisthub. Pagat doubles it instead.
- Sources: the rulebook and the two further pages are listed with the date they were read.

### Differences kept

- A 30 to 30 deal doubles the next deal (Pagat, Whisthub). The tournament rulebook says the next deal is not doubled. Kept because the file is the social game to 101, where both sources for that form double it; a decision for the maintainer if the tournament form is wanted instead.
- Game is 101 points (Pagat, Whisthub, Wikipedia). The tournament rulebook has no target.
- Consecutive 30 to 30 deals double again each time. No source read covers the case; it is inferred.
- Doubling carried from a tied deal multiplies on top of the limit of four, as in Pagat's worked example.
- Agreement on the rest with the rulebook and with Pagat: four players in fixed partnerships, 32 cards ranking ten, ace, king, queen, jack, nine, eight, seven, values 5, 4, 3, 2, 1 for 60 in all, first dealer by highest card, deal of three, two, three clockwise, the dealer's choice of a suit or no trumps with no trumps counting double, the lead from the dealer's left, the duty to follow suit, to beat an opponent's winning card, to trump and overtrump an opponent, no such duty when partner is winning, no undertrumping unless the hand is all trumps, and the excess over 30 as the score.
- Blind no trumps, named before looking at the cards and counting four times, is a house rule on the Pagat page and is not offered.
- The file does not hide the other players' hands until trump is named (the rulebook hides all three, Pagat only the partner's).

### Cannot be expressed yet

- Penalties for misdeals, revokes and signalling.

### Not checked

- Pagat's page on French Manille: no such page was found; its group page names the French game without describing it.
- Whether the owner wants the dealer-names-trump form is still open; the comparison above assumes it.
