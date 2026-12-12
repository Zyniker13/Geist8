# Rummy (rummy.standard)

- Rule source: [Pagat: Rummy](https://www.pagat.com/rummy/rummy.html), read 2026-12-12.
- Mechanic family: `deal`, `turn-play`, `score`.

## Variant choices

- Basic rummy: one new meld a turn, any number of lay-offs, ace low, going out with or without a final discard.
- When the stock runs out the discard pile is turned over without shuffling.

## Inferred or simplified

- The points for game default to 100. The rule page leaves the target to agreement.
- Melds on the table are groups in one shared zone; see `docs/mechanics/turn-play.md` for groups.
- A player who took the top discard and holds no other card cannot discard and the turn simply ends.
- Nothing here has been run. The Parlor engine is not in this repository.

## Official-rules assessment (2026-12-12)

- Official rules: None. No governing body publishes rules for this game.
- Sources compared:
  - [Pagat: Rummy](https://www.pagat.com/rummy/rummy.html), authoritative, not official, read 2026-12-12. Copyright John McLeod, 2003 to 2012.
  - [Bicycle: Rummy (Rum)](https://bicyclecards.com/how-to-play/rummy-rum/), authoritative, not official, read 2026-12-12. Copyright Bicycle Cards, all rights reserved.
- Usable: yes, both, in our judgment. Free to read on the publisher's own site with no sign-up, payment or terms to accept.
- Set aside: nothing.

### Other rulesets of this game

- Basic rummy as Pagat gives it (this file): one new meld a turn, ace low, winner scores the cards left in the other hands.
- Basic rummy as Bicycle gives it: the same deal (ten, seven or six cards), the same draw, discard and stock rules and the same card values, but with no limit on melds in a turn, and with a player who goes out in one turn without having melded before being paid double. Pagat lists both as house rules. Bicycle also has the winner deal next when two play.
- Block rummy, penalty-point scoring and the other house rules listed on the Pagat page: named only.

### Differences found and fixed

- None in the rules. The Bicycle page is added to the source list and the version raised to 2.0.1.

### Differences kept

- One new meld a turn (Pagat's basic rule; Bicycle sets no limit).
- No bonus for going out in one turn (a house rule on Pagat, a rule on Bicycle).
- The points for game default to 100. Neither source gives a figure; both leave the length of the game to agreement.
- The deal passes to the left, which for two players is the same as alternating (Pagat).

### Cannot be expressed yet

nothing

### Not checked

nothing
