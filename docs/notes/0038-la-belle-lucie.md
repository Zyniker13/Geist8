# 0038 — La Belle Lucie

## The game

La Belle Lucie (a.k.a. Lovely Lucy, The Fan, Clover Leaves) is a patience game
for one player, representative of the "fan" family. The aim is to transfer all
cards to the foundations. It is very hard to win under the default rules.

## Standard form built here

- **Deal:** seventeen fans of three cards each, with a single card counting as
  an eighteenth fan (52 cards); all face up; no stock.
- **Tableau:** only the top card of each fan may be played. It moves onto a
  higher card of the **same suit** (the fans build down by suit).
- **Foundations:** built up by suit in ascending order from the ace; any ace
  may be moved to a foundation at once.
- **Empty fans:** when a fan becomes empty it cannot be filled again, even
  with a king.
- **Reshuffle:** once all possible moves are exhausted the tableau is
  reshuffled and redealt in fans of three; two reshuffles are allowed.
- **Match:** nine deals by default (`options.holes`, 1–18); the player with the
  fewest total moves across the deals wins.

## Sources

Pagat has no per-game page for La Belle Lucie (decision 0038 records this), so
the profile cites the game's Wikipedia article and the books it cites:

- Wikipedia: La Belle Lucie — https://en.wikipedia.org/wiki/La_Belle_Lucie
- Parlett, *The Penguin Book of Card Games* (1987), "La Belle Lucie (Fan)"
  p.426 — ISBN 1-85051-221-3
- Arnold, *The Complete Book of Card Games* (2010), pp.73-75

## Variants left out

- Trefoil (aces moved out first, sixteen fans of three).
- The shuffle-and-redeal scoring variants.
- Midnight Oil, Alexander the Great, and the other fan-family cousins.

## Mechanic

`solitaire.turn` with `style: belleLucie` in `parlorlab/solitaire.py`
(`_belle_lucie_moves`, `_belle_lucie_can_stack`, `_belle_lucie_apply`,
`belle_lucie_done`): seventeen fans of three plus a single (the deal mechanic
gained a `fans` packet option); a fan's top moves onto a higher card of the
same suit or to the foundations built up by suit from the ace; an empty fan is
never refilled.

## Playtest

1,000/1,000 seeded deals finished clean — every deal ends with no fan's top
playable, scored by moves. The M13 "clean" criterion met for La Belle Lucie (a
real finish, not a documented exception).