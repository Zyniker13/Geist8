# 0038 — Accordion

## The game

Accordion (a.k.a. The Idle Year, Tower of Babel, Methuselah) is a patience game
for one player, named for the way the layout alternately grows and shrinks. The
aim is to compress the whole deck into one pile. It is exceedingly difficult to
win (about one deal in a hundred).

## Standard form built here

- **Deal:** the cards from the entire deck (French 52) are spread out in a
  single line of piles, one card to each pile.
- **Move:** a pile can be moved on top of another pile immediately to its left,
  or three piles to its left, when the top cards of the two piles have the same
  suit or the same rank. Gaps left behind are filled by moving piles to the
  left.
- **Choice:** the player is not required to make a particular move if they
  prefer not to.
- **Win:** the game is won when all cards are compressed into one pile.
- **Match:** nine deals by default (`options.holes`, 1–18); the player with the
  fewest total moves across the deals wins.

## Sources

- Wikipedia: Accordion (card game) —
  https://en.wikipedia.org/wiki/Accordion_(card_game)
- Bathe, *Card & Dice Games* (2004), "Accordion" p.7 — ISBN 1-889752-06-1
- Morehead, *Hoyle's Rules of Games* (3rd ed., 2001), "Accordion" p.202 —
  ISBN 0-451-20484-0

## Variants left out

- Dick's strict rules (a packet must be moved if possible, to its nearest
  neighbour).
- The original one-at-a-time deal (place a new card only when no moves are
  available).
- Qui Sace (the Italian name, possibly the same game).

## Mechanic

`solitaire.turn` with `style: accordion` in `parlorlab/solitaire.py`
(`_accordion_moves`, `_accordion_can_move`, `_accordion_apply`,
`accordion_done`): the whole deck in a single line of 52 single-card piles; a
pile moves onto its immediate left neighbour or three piles to its left when
the top cards share suit or rank; the deal is over when no pile can move
(stuck) or all cards are in one pile (won).

## Playtest

1,000/1,000 seeded deals finished clean — every deal ends with no pile movable
or all cards in one pile, scored by moves. The M13 "clean" criterion met for
Accordion (a real finish, not a documented exception).