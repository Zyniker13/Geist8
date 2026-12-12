# Durak (durak.standard)

- Rule source: [Pagat: Podkidnoy Durak](https://www.pagat.com/beating/podkidnoy_durak.html), read 2026-12-12.
- Mechanic family: `deal`, `turn-play`.
- Variant overlay: `durak.transfer` adds the transfer of an attack and extends this file at version 2.

## Variant choices

- Each player for themselves, 36 cards. With two to four players every player but the defender may throw in; with five or six only the two neighbours of the defender.
- A match is one deal and ranks everyone but the fool equally. The earlier target option is gone because the game has a loser and no score.
- The exchange of the trump six for the turned trump is left out. The rule page has the exchange in its main rules and names play without it as a variation.

## Inferred or simplified

- The attacker may open with several cards of one rank together. Cards thrown in later are played one at a time and each is answered before the next.
- The first attacker is the holder of the lowest trump. The rule page also mentions the player to the dealer's left, which is used here only when nobody holds a trump.
- `throwers()` lists the players who may throw in, in order of priority: the first attacker, the player to the defender's left, then (four players) the player opposite. A player with no cards is left out. `deal.passes` counts how far down that list the turn has gone.
- The turned trump card stays hidden in the stock zone and is announced by a `trumpCard` event, since a zone cannot show one card only.
- Nothing here has been run. The Parlor engine is not in this repository.

## Official-rules assessment (2026-12-12)

- Official rules: None. No governing body publishes rules for this game. One search for a federation or published tournament rules, in English and Russian, found none.
- Sources compared:
  - [Pagat: Podkidnoy Durak](https://www.pagat.com/beating/podkidnoy_durak.html), authoritative, not official, read 2026-12-12. Copyright notice names John McLeod, 1998 to 2019.
  - [Wikipedia: Durak](https://en.wikipedia.org/wiki/Durak), general reference, not official, read 2026-12-12. Licence notice not captured in this reading.
- Usable: yes. Both are read freely on the publisher's own site with no sign-up, payment or terms to accept. Only facts were compared; no wording was copied. This is our judgment.
- Set aside: nothing.

### Other rulesets of this game

- Transfer Durak (Perevodnoy): `durak.transfer`, assessed separately in its own note.
- Partnership Durak for four (two against two) or six (two teams of three, or three pairs): described on both pages. This file is the game for individuals only; no partnership file exists.
- Forms with 24 or 52 cards and the two-trump northern form are named on the Pagat page and are not modelled.

### Differences found and fixed

- Who may throw in with four players (DUK-2.3, `throwers()`). The file let only the first attacker and the player to the defender's left throw in at every table size. Both sources let every player but the defender join the attack in a four-player game for individuals; Pagat limits it to the defender's two neighbours only at five or six. Now the player opposite the defender may throw in when four play, last in priority.
- Priority among attackers (DUK-2.3, `throwers()`, `deal.turnTo`). The rule text gave the first attacker priority, but the list of throwers was in seat order, so the lowest seat was asked first. The list is now built in priority order (first attacker, defender's left, then the rest clockwise) and the turn walks down it by the number of passes. Both sources give this order.
- Opening with several cards (DUK-2.1, action `attack`). The file allowed one opening card. Pagat's attack and defence section lets an attacker play several legal cards at once, such as two of one rank. The opening attack may now be one card or several of one rank, within the bout limit.

### Differences kept

- Trump six exchange left out. Pagat has it in its main rules (the holder of the six of trumps may swap it for the turned trump) and names play without it as a variation; Wikipedia does not have it. Variant choice. It also needs an action by a player who is not on turn, which the turn mechanic does not offer.
- Five and six players: only the defender's two neighbours attack. This is Pagat's rule; Wikipedia lets everyone but the defender attack at any size. Variant choice.
- With four players Pagat lets the second attacker stop the third from playing. Here the third simply comes last in priority. Simplification.
- First attacker when nobody holds a trump: the player to the dealer's left. Neither source covers the case.
- One deal is a match, so the rules for later deals (the loser deals, the player to the dealer's left attacks first) do not arise.
- Pagat's rule that anyone but the dealer who touches the pack becomes the fool is table etiquette and is not modelled.
- Wikipedia's names for losing to a final six are not modelled; they do not change the result.

### Cannot be expressed yet

- The trump six exchange at a moment when its holder is not on turn.

### Not checked

- Nothing was run. No Russian-language rule text was read.
