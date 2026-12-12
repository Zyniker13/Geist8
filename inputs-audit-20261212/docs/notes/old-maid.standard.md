# Old Maid (old-maid.standard)

- Rule source: [Pagat: Old Maid](https://www.pagat.com/passing/oldmaid.html), read 2026-12-12.
- Mechanic family: `deal`, `turn-play` (discarding pairs, then drawing).

## Variant choices

- One queen is removed, so the odd card is a queen. Pairs are any two cards of the same rank.
- The player to the dealer's left draws first, from the dealer.

## Inferred or simplified

- Discarding a pair is forced as soon as a player holds one. At the table a player could keep a pair by oversight.
- Everyone who gets rid of their cards shares the win; the game has one loser.
- Nothing here has been run. The Parlor engine is not in this repository.

## Official-rules assessment (2026-12-12)

- Official rules: None. No governing body publishes rules for this game. One search found none.
- Sources compared:
  - [Pagat: Old Maid](https://www.pagat.com/passing/oldmaid.html), authoritative, not official, read 2026-12-12. Copyright notice names John McLeod, 1996 to 2022.
  - [Bicycle: Old Maid](https://bicyclecards.com/how-to-play/old-maid), card maker's rules, authoritative, not official, read 2026-12-12. Footer claims copyright for Bicycle Cards, 2026, all rights reserved.
- Usable: yes. Each source is read freely on its publisher's own site with no sign-up, payment or terms to accept. Only facts were compared; no wording was copied. This is our judgment.
- Set aside: special Old Maid and Black Peter packs, which are publishers' products. The file uses a standard pack.

### Other rulesets of this game

- Black Peter and other forms with a jack removed, the form in which the holder of the odd card wins, and the Turkish form with three kings removed and play to the right: named on the Pagat page. Not modelled.

### Differences found and fixed

- Turn after a player goes out (OM-3.1, `nextPlayer` of the play phase). The file had the next player draw from the nearest player on the right who still held cards. Pagat says that when a player gets rid of all their cards the turn passes to the next player to the left, who offers their hand to the player after. So when a player goes out by pairing the card just drawn, the next player does not draw and the player after draws from them. The file now does this. Bicycle does not cover the case, so this fix rests on Pagat alone.

### Differences kept

- Pairs are discarded face up. Pagat does not say; Bicycle has them put down face down. Kept face up so that every player can see the pairs are true pairs.
- Discarding a pair is forced. Bicycle makes a false pair lose the game; the file cannot produce one.
- Of three cards of a rank two are discarded and one kept, as Bicycle says.
- Two to eight players. Both sources say two or more.

### Cannot be expressed yet

- Nothing.

### Not checked

- Nothing was run.
