# Scopa (scopa.standard)

- **Rule source:** Pagat — Scopa, <https://www.pagat.com/fishing/scopa.html> (primary).
- **Mechanic family:** Fishing / capture — play a card to the table to take a card of equal value, or a set of cards whose values sum to it; score for sweeps, the most cards, the most coins, the settebello and the best primiera.

## Variant choices

- **Players:** Two (default two). The catalogue's three-, four- (partnership) and six-player variants are deferred to M6 as separate files.
- **Deck:** Italian 40 — the French 52 with the 8s, 9s and 10s removed (12 cards). Ranks: A, 3, K, Q, J, 7, 6, 5, 4, 2.
- **Deal:** Three cards to each player, then four cards face up on the table; the rest is the stock. If the four face-up cards include three or four kings the deal is re-dealt by the same dealer (sweeps would be impossible).
- **Staggered dealing:** After all players have played their first three cards, the dealer deals three more to each; this repeats until all cards are dealt and played.
- **Turn:** The non-dealer plays first and the turn passes to the right. A turn is one card played face up to the table.
- **Capture:** A played card captures a face-up card of equal value, or, only when no single card matches, a set of two or more face-up cards whose values sum to the played card's value. Among several matching singles or several sets the player chooses. A card that can capture must capture; if nothing matches the card is added to the table.
- **Sweep (scopa):** A capture that empties the table is a sweep; the played card is kept face up in the pile to record it. A capture with the last card played in the deal is never a sweep.
- **Leftover:** When all cards are played, any cards left on the table go to the player who last made a capture.
- **Capture values:** King 10, queen 9, jack 8, 7–2 their face value, ace 1.
- **Scoring (per deal):** 1 point per sweep; 1 for the most cards (tie: none); 1 for the most coins/diamonds (tie: none); 1 for holding the seven of coins (settebello); 1 for the best primiera (one card of each suit, seven 21 / six 18 / ace 16 / five 15 / four 14 / three 13 / two 12 / K-Q-J 10; tie: none).
- **End:** First to the target (default 11) over as many deals as it takes wins; a tie for the target is broken by another deal.
- **Dealer:** Fixed first dealer; rotates right.

## Not modelled (deferred)

- Three-, four- (partnership) and six-player variants — partnership games with different deal sizes; the base is two players with no teams, so a variant overlay cannot add teams or restructure the deal (decision 0041).
- Scopa d'assi (a separate option named in the catalogue), and the other regional variants (asso pigliatutto, scopa di quindici, re bello, napola, etc.).

## Official-rules assessment (2026-12-12)

- Official rules: None. No governing body publishes rules for this game. The Federazione Italiana Gioco Scopone (FIGS) exists and governs scopone, the four-player relative of scopa; the title of its rulebook names scopone only. Its site, `federazionescopone.it`, failed with a client error on both pages tried, so nothing of it was read, and a copy of its rulebook on another site was not used. No federation for two-player scopa was found.
- Sources compared:
  - [Pagat: Scopa](https://www.pagat.com/fishing/scopa.html), authoritative, not official, read 2026-12-12. Copyright notice names its author, 2020 to 2022.
  - [Wikipedia: Scopa](https://en.wikipedia.org/wiki/Scopa), independent secondary, not official, read 2026-12-12. Text under a free licence. It says outright that the game has no formal rules.
  - [Pagat: Scopone](https://www.pagat.com/fishing/scopone.html), read 2026-12-12 only to confirm the two capture rules below.
- Usable: yes, in our judgment. All are free to read on their publishers' sites with no sign-up, payment or terms. Only facts were compared; the wording is ours.
- Set aside: the FIGS rulebook (it is for scopone, and its site refused).

### Other rulesets of this game

- Scopone (four players, nine or ten cards each) is a different game with its own federation; it is not in this file.
- Pagat variations, none in our file: calling oneself out during a deal, another scale for the primiera (two to seven at face value, ace five and a half, court cards a half), Asso Pigliatutto, Scopa d'Assi, Scopa di Quindici, Re Bello, Napola, Scopa con le Scalette, Bazzica, Scopa Corse, Chkobba, Hurrikan.
- Wikipedia counts a primiera with a suit missing (three sevens make 63); Pagat says a player without a card in every suit cannot score it. Our file follows Pagat.

### Differences found and fixed

- SCP-2.2: the file let the player choose between a single matching card and a set adding up to the played card. Both sources say the single card must be taken and a set may be taken only when no single card matches. The rule text now says so, and also says that a card able to capture must capture.
- SCP-2.3: the file did not say that a capture with the last card of the deal is never a scopa. Both sources say it is not. The rule text now says so.
- SCP-4.5: the text now says that a player with no card of one suit cannot score the primiera (Pagat). The score phase already required a prime above zero.
- `sources`: the Pagat entry now carries the date it was read, and the Wikipedia article is added as secondary.

### Differences kept

- Two players only; target 11; a tie in cards, coins or primiera scores for nobody; the higher score wins when both pass the target, and level scores play another deal. All as Pagat.
- `orders.natural` holds briscola's ranking, which scopa does not use. Left alone.

### Cannot be expressed yet

- The two capture rules fixed above are now in the rule texts only. The play phase is the older `fishing.capture` form, whose parameters (`match: singleOrSetSum`, `choice: player`, `sweep.if: tableEmptyAfterCapture`) have no documented value for "single card first" or "not on the last card". No such value is in the example files or in `docs/mechanics/turn-play.md`, so none was invented. Until the phase is rewritten the encoded play may allow a set where a single card matches, and may count a sweep on the last card.

### Not checked

- The variables `cards`, `coins` and `sweeps` are read by the score phase but set by no effect in the file; the older mechanic is assumed to keep them. The names `fishing.capture`, `scopa.prime`, `pile`, `redealIf` and `table.kings` were not found in a search of the engine sources. The rules were assessed; the mechanic names were left as they were.
- FIGS site: `federazionescopone.it` failed with a client error.
