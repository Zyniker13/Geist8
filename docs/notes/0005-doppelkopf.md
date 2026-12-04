# Doppelkopf (proposed ruleset, proposal 0005)

**Status:** proposed — exercises `players.teams: "assigned"` (proposal 0005),
not in the catalogue. Decision 0005 records the hidden card-based partnership
as the blocker.

## Source

Rules written from the public description at https://www.pagat.com/schafkopf/doko.html
and the DDV summary at https://doko-verband.de/regeln/, in our own words. No
rulebook text copied.

## What it uses

- `players: {"teams": "assigned"}` with the seat var `team`
  (`"initial": "null"`) — proposal 0005. The assignment effect runs in
  `deal.then`: `set seat.team[s] to contains(hand(s), 'QC') ? 1 : 0`, so the
  two queens of clubs are the hidden partnership; `team()`/`partner()`/
  `opponents()` and the trick-taken piles read the map.
- `deck: {"base": "euchre-24", "copies": 2}` — the 48-card Doppelkopf pack
  (two short decks).
- A static `strength` def encodes the trump order: jack of diamonds > jack of
  clubs > queen of diamonds > queen of clubs > ten of hearts > remaining
  diamonds > non-trumps (A K 9 inside side suits).
- `trick-play` with `follow.mustFollow`, `highestTrumpElseLedSuit`, points
  per trick (A 11 / 10 10 / K 4 / Q 3 / J 2) into a seat var folded to teams
  in the score phase, last trick +10, running team score to a target.

## Deliberate simplifications (naive-policy constraints)

- **No announcements.** Re/Kontra, Hochzeit (wedding), Armut (poverty),
  solo contracts and the 40-card option are out of scope (decision 0005
  names them secondary); the bid phase is a health round the naive players
  always pass, kept so the catalogue's auction shape is exercised without
  changing the deal.
- **No sheep's head / card-point thresholds** on the deal score: the deal
  simply adds card points to the partnership that took them.
- **No Fuchs/charlie bonuses**, no doubling rounds.
- The card-point pool is 240 per deal (2× the 120-card jass values), so the
  target default is 240 (one clean deal wins; a typical deal is split
  220–240 plus the last-trick bonus).

## Playtest expectations

1,000-game playtest: all games finish; every deal assigns the partnership
from the two QC holdings (both are on the table because the deck has two
copies); trick piles and score land on the assigned teams.
