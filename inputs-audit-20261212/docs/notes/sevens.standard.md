# Sevens (sevens.standard)

- Rule source: [Pagat: Fan Tan (Sevens)](https://www.pagat.com/layout/sevens.html), read 2026-12-12.
- Mechanic family: `deal`, `layout.turn`, `score`.

## Official-rules assessment (2026-12-12)

- Official rules: None. No governing body publishes rules for this game. One search found none.
- Sources compared:
  - [Pagat: Fan Tan (Sevens)](https://www.pagat.com/layout/sevens.html), authoritative, not official, read 2026-12-12. Copyright notice names John McLeod, 1995 to 2010.
  - [Bicycle: Fan Tan](https://bicyclecards.com/how-to-play/fan-tan/), card maker's rules, authoritative, not official, read 2026-12-12. Footer claims copyright for Bicycle Cards, 2026, all rights reserved.
- Usable: yes. Each source is read freely on its publisher's own site with no sign-up, payment or terms to accept. Only facts were compared; no wording was copied. This is our judgment.
- Set aside: nothing.

### Other rulesets of this game

- Pagat's main form: ace high, so each suit builds from the seven up to the ace and down to the two; the player to the dealer's left starts; no stakes; the first player out wins. This file follows it.
- Bicycle's Fan Tan: ace low, so each suit builds up to the king and down to the ace; every player puts a chip in the pot before the deal and a chip for each turn without a play; players dealt fewer cards put in one more chip; the winner takes the pot and a chip from each opponent for each card left; over several deals each card left counts a point against its holder and the lowest total wins when someone reaches 100. Pagat names ace low and the chip pool as variations. The file differs from this form in the ace, and its `chipPool` option covers only part of the stakes (see below).
- Starting with the seven of diamonds: a variation on the Pagat page; the file has it as the `firstPlayer` option.

### Differences found and fixed

- None in the rules. The Pagat source had no date of reading; it has one now, and the Bicycle page was added to the source list.

### Differences kept

- The ace is high, as in Pagat's main form. Bicycle has it low. Variant choice.
- The default game has no stakes, as in Pagat's main form. Bicycle plays for chips as standard.
- A match is one deal. Bicycle's running score to 100 is not modelled.

### Cannot be expressed yet

- The chip pool in full. SEV-4.1 says the winner takes the pool (one chip from each player and one for each pass) and a chip for each card left. The encoded effect credits the winner only with the cards left in the other hands. Counting passes needs an effect on a pass, which `layout.turn` as used here does not show, and the losers are not debited.
- With the seven of diamonds option, Pagat has the holder lead that card. The file fixes who starts but its `legal` rule does not force the first card.
- Bicycle's penalties for passing with a playable card do not arise: the file does not let a player pass who can play.

### Not checked

- Nothing was run. This file still uses the older `layout.turn` mechanic and was not rewritten; its mechanic names were left as they are.
