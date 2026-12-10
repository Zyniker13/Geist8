# 0038 — Yukon

## The game

Yukon is a patience game for one player, a Klondike relative with no stock and
a different way of moving the tableau. The aim is to build all fifty-two cards
onto the four suit foundations.

## Standard form built here

- **Deal:** seven columns of 1, 6, 7, 8, 9, 10, 11 cards (52 total); the top
  five cards of each column are face up and the rest face down. There is no
  stock — every card is dealt at the start.
- **Tableau:** any face-up card may be moved together with the cards on top of
  it. The cards below the moving card need not be in any order; only the
  moving card and the card it lands on must form a descending sequence in
  alternate colour (a red 3 may move onto a black 4, and the cards below the
  red 3 may differ).
- **Empty columns:** the top card of an empty column may be a king or a run
  led by a king.
- **Foundations:** four, built up by suit from the ace to the king.
- **Match:** nine deals by default (`options.holes`, 1–18); the player with the
  fewest total moves across the deals wins.

## Sources

Pagat has no per-game page for Yukon (decision 0038 records this), so the
profile cites the game's Wikipedia article and a cited book:

- Wikipedia: Yukon (solitaire) — https://en.wikipedia.org/wiki/Yukon_(solitaire)
- Roya, *Card Night: Classic Games, Classic Decks, and the History Behind
  Them* (2021), "Yukon" p.47 — ISBN 9780762473519

## Variants left out

- Russian Solitaire (building by suit instead of alternate colour).
- Variants that remove the king-only restriction on empty columns.
- Alaska and Australian Patience (closely related).

## Mechanic

`solitaire.turn` with `style: yukon` in `parlorlab/solitaire.py`
(`_yukon_moves`, `_yukon_tail`, `_yukon_can_land`): any face-up card moves with
the cards on top of it (the tail below the landing card need not be ordered),
the landing card must be a descending alternate-colour sequence on the target,
an empty column takes a king-led tail, and foundations build up by suit. The
deal mechanic gained a `faceUpCount` packet option (the top N cards of each
column face up) for the Yukon layout.

## Playtest

Plays legally end to end and conserves all 52 cards; the foundations fill under
greedy play but slowly (Yukon is a hard patience game — a real win needs deep
search), so under naive play it neither wins nor reaches a truly dead position.
A documented exception like klondike, freecell, spider, baker's dozen and forty
thieves (docs/SUPPORT.md). The match runs its full hole count and ranks by
moves.