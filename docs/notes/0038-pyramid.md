# 0038 — Pyramid

## The game

Pyramid is a patience game for one player. The aim is to clear the whole
pyramid by removing pairs of cards whose values total 13.

## Standard form built here

- **Deal:** one card face up at the top, then two beneath it, then three, and
  so on to a row of seven — 28 cards in a pyramid, all face up; the remaining
  24 form the stock.
- **Remove:** pairs of uncovered cards may be removed to the foundation when
  their values total 13 (aces 1, kings 13); a king may be removed alone. A
  card is uncovered when the two cards beneath it in the next row are gone.
- **Stock:** one card at a time may be drawn to the waste; the stock is passed
  through only once.
- **Waste:** the top card of the waste may be matched with any uncovered
  pyramid card at any time.
- **End:** the deal is over when the stock is exhausted and no more pairs can
  be made; the fewer cards left in the pyramid, the better — a perfect score
  clears every card.
- **Match:** nine deals by default (`options.holes`, 1–18); the player with the
  fewest total cards left across the deals wins.

## Sources

- Wikipedia: Pyramid (solitaire) —
  https://en.wikipedia.org/wiki/Pyramid_(solitaire)
- Running Press, *The Little Book of Solitaire* (2002), "Pyramid" pp.70-73 —
  ISBN 0-762413816

## Variants left out

- Relaxed Pyramid (only the pyramid cards must be cleared).
- Tut's Tomb / King Pyramid.
- Par Pyramid (the waste turned over and dealt as a new stock twice).
- Six-row (21-card) and other layout variants.

## Mechanic

`solitaire.turn` with `style: pyramid` in `parlorlab/solitaire.py`
(`_pyramid_moves`, `_pyramid_uncovered`, `_pyramid_pair_ok`, `_pyramid_apply`):
the 28 pyramid cards are dealt as 28 slots in row-major order (a `pyramid` deal
packet option in `parlorlab/deal.py`); a card is uncovered when the two slots
beneath it in the next row are empty; pairs totalling 13 (or a lone king)
remove to the foundation; the stock is drawn to the waste and the waste's top
is matchable.

## Playtest

1,000/1,000 seeded deals finished clean — every deal ends with the stock
exhausted and no pairs left, scored by the cards left in the pyramid. The M13
"clean" criterion met for Pyramid (a real finish, not a documented exception).