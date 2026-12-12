# Briscola (briscola.standard)

- **Rule source:** Pagat — Briscola, <https://www.pagat.com/aceten/briscola.html> (primary).
- **Mechanic family:** Ace-ten / point-trick — a trump suit is set by a face-up card and players score points from the aces, threes, kings, queens and jacks in the tricks they take.

## Variant choices

- **Players:** Two (default two). The catalogue's three-, four- (partnership) and six-player variants, and called-briscola, are deferred to M6 as separate files.
- **Deck:** Italian 40 — the French 52 with the 8s, 9s and 10s removed (12 cards). Ranks from high to low: A, 3, K, Q, J, 7, 6, 5, 4, 2. The `natural` order in the file lists them from low to high, as every other ruleset does.
- **Deal:** Three cards to each player, then one card turned face up near the undealt pile; its suit is the briscola (trump). The remaining cards form the stock.
- **Lead:** The player to the dealer's right leads the first trick; the winner of each trick leads the next.
- **Follow:** No obligation to follow suit; a player may play any card.
- **Trick winner:** If no trump is played, the highest card of the led suit wins (a card of a different suit loses to the led suit). If one or more trumps are played, the highest trump wins.
- **Draw after trick:** After each trick the winner draws from the stock first, then the loser draws.
- **Stock exhausted:** When the stock is empty, the loser of the last trick takes the face-up briscola card, and play continues without drawing until all cards are played.
- **Card values (in tricks):** Ace 11, three 10, king 4, queen 3, jack 2, all others 0. The points of the tricks a player takes are added to their score.
- **End:** A single deal; the player with the most points (at least 61 of 120) wins. An equal score (60–60) is a draw.
- **Dealer:** Fixed first dealer; the deal passes to the right (the other player, with two).

## Not modelled (deferred)

- Three-, four- (partnership) and six-player variants — partnership games with different deal sizes; the base is two players with no teams, so a variant overlay cannot add teams or restructure the deal (decision 0041).
- Called-briscola (a named trump suit) — Pagat's standard Briscola sets trump from the turned-up card; no clean Pagat source for a named-trump variant (decision 0041).
- The "scopa d'assi" and other ace-ten regional variants.

## Official-rules assessment (2026-12-12)

- Official rules: None. No governing body publishes rules for this game. The Federazione Italiana Gioco Scopone (FIGS) exists and governs scopone, the four-player relative of scopa; the title of its rulebook names scopone only. Its site, `federazionescopone.it`, failed with a client error on both pages tried, so nothing of it was read, and a copy of its rulebook on another site was not used. No federation for briscola was found.
- Sources compared:
  - [Pagat: Briscola](https://www.pagat.com/aceten/briscola.html), authoritative, not official, read 2026-12-12. Copyright notice names its author, 1995 to 2022.
  - [Wikipedia: Briscola](https://en.wikipedia.org/wiki/Briscola), independent secondary, not official, read 2026-12-12. Text under a free licence.
- Usable: yes, in our judgment. Both are free to read on their publishers' sites with no sign-up, payment or terms. Only facts were compared; the wording is ours.
- Set aside: the FIGS rulebook (wrong game, and its site refused).

### Other rulesets of this game

- Match play: both sources say briscola is usually played as the best of three or five games. Our file is one game of one deal.
- Pagat variations: a turned-up ace or three is put back and another card turned; a target of 120 over two deals; three, four and six players; Briscola Chiamata, Briscola a 31, Schembil, Briscola Scoperta, Briscolone, Briškula. None is in our file.
- Wikipedia adds that the holder of the two of trumps may take the turned-up card at the start. Pagat does not have this; our file does not either.
- In southern Italy the queen and jack change places in rank (Pagat). Our file uses the usual order.

### Differences found and fixed

- Card order (file against itself): `orders.natural` listed the ranks from high to low, but `strength` reads a higher index as a stronger card, as every other ruleset does, so the two beat the ace. The list now runs from low to high: 2, 4, 5, 6, 7, jack, queen, king, three, ace. Both sources give that ranking.
- BRI-4.1 and `setup.dealerRotation`: the file passed the deal to the left. Both sources say deal and play go anticlockwise, so the deal now passes to the right. With two players the result is the same.
- BRI-5.1 now states the figures both sources give: 120 points in the pack, 61 to win, 60 each a draw. The encoded result is unchanged.
- `sources`: the Pagat entry now carries the date it was read, and the Wikipedia article is added as secondary.

### Differences kept

- One deal is a whole game; no best-of-three or best-of-five match. Simplification; worth a decision.
- Two players only.
- BRI-2.1 says the player to the dealer's right leads, and the phase names `left(dealer, 1)`. With two players that is the same seat.

### Cannot be expressed yet

nothing

### Not checked

- This file is in the older style. The names `briscolaWinner`, `loserOfLastTrick`, `lastDealt` and the `drawAfterTrick` and `onStockEmpty` parameters are documented neither in the example files nor in `docs/mechanics/turn-play.md`, and a search of the engine sources did not find them. The rules were assessed; the mechanic names were left as they were.
- FIGS site: `federazionescopone.it` failed with a client error.
