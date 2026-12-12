# War (war.standard)

- Rule source: [Pagat: War](https://www.pagat.com/war/war.html), read 2026-12-12.
- Mechanic family: `deal`, `turn-play`.

## Variant choices

- Two players. A war is one card face down and one face up.
- A player who cannot complete a war loses, which is the first of the choices the rule page offers.

## Inferred or simplified

- The two cards are turned one after the other, not at the same moment. Nobody has a choice, so the result is the same.
- The order in which won cards go under the winner's pile is not fixed by the rule page; here it is the order the engine moves them.
- There is no cap on the length of a game. A cap or cycle check is left to the engine.
- Nothing here has been run. The Parlor engine is not in this repository.

## Official-rules assessment (2026-12-12)

- Official rules: None. No governing body publishes rules for this game. One search found none.
- Sources compared:
  - [Pagat: War](https://www.pagat.com/war/war.html), authoritative, not official, read 2026-12-12. Copyright notice names John McLeod, 1995 to 2017.
  - [Bicycle: War](https://bicyclecards.com/how-to-play/war), card maker's rules, authoritative, not official, read 2026-12-12. Footer claims copyright for Bicycle Cards, 2026, all rights reserved.
- Usable: yes. Each source is read freely on its publisher's own site with no sign-up, payment or terms to accept. Only facts were compared; no wording was copied. This is our judgment.
- Set aside: nothing.

### Other rulesets of this game

- War for three or four players: on the Pagat page (17 or 13 cards each, everyone takes part in a war). Not modelled; the file is for two.
- Wars of three cards face down, jokers, wars sized by rank, and the Russian, German and Syrian relatives: named on the Pagat page. Not modelled.

### Differences found and fixed

- Both players short of cards for a war (WR-2.3). The file made this a draw whenever neither player had two cards. Pagat's first rule for the case has the player who runs out first lose, with a draw only when both run out together. Now the player with fewer cards loses and equal counts are a draw. Bicycle does not cover running out, so this rests on Pagat alone.

### Differences kept

- A player who cannot complete a war loses. Pagat gives this and a second rule (the last card is turned up and used for the rest of the war) without choosing between them. Variant choice.
- One card face down and one face up in a war, as both sources have it.
- Length of the game. Both sources end the game only when one player holds every card. Pagat says this can take a long time; neither gives a time limit, a cap on turns or another way to stop, and neither says whether a game can fail to end. The file has no cap and nothing in it rules out a position that repeats. Adding a cap would be a house rule with no source, so it is left for the maintainer to decide.

### Cannot be expressed yet

- Nothing.

### Not checked

- Nothing was run.
