# 0041 — Canfield: wrapping foundations, the reserve, and the deal flips

## Context

The maintainer's 2026-12-08 correction (ROADMAP.md) un-blocks Canfield: it
builds four foundations by suit from a random starting rank and wraps king to
ace (not the "single suit-agnostic foundation" decision 0038 recorded). Where
`solitaire.turn` could not express the layout, the mechanism is added to the
interpreter with tests, as the correction directs.

Canfield needs three things the solitaire and deal mechanics did not have:

1. **Wrapping foundations.** The foundations build up in suit but wrap from
   king to ace: after a king, an ace of the same suit may be played, continuing
   a new run. `_foundation_ok` had no wrap option.
2. **A reserve (the demon).** Thirteen face-down cards beside the foundations,
   their top turned up and playable whenever possible. The deal mechanic had no
   way to turn a zone's top card face up in place, and no columned `each` to
   deal one card to each of four tableau piles.
3. **A canfield move style.** The reserve's top and the waste's top are both
   playable to the tableau and foundations; the tableau packs down in
   alternating colour.

## Decision

- **`wrap` option in `_foundation_ok`** (`parlorlab/solitaire.py`): when set,
  an ace may be played onto a completed king run of the same suit, continuing a
  new run. The default stays no-wrap, so klondike, freecell, spider, yukon and
  forty thieves are unchanged.
- **`flipTop` deal param** (`parlorlab/deal.py`): turn the top card of a zone
  face up in place (the reserve's demon), without moving it.
- **Columned `each`** (`parlorlab/deal.py`): a packet with `columns` and `each`
  deals `each` cards to each of the `columns` columns (Canfield's four tableau
  piles); `_column_distribution` already reads `each` as a uniform count.
- **`solitaire.turn` style `canfield`** (`parlorlab/solitaire.py`):
  `_canfield_moves` offers the reserve's top and the waste's top to every
  tableau column and foundation, the tableau's tops to the foundations, and
  tableau-to-tableau moves on the alternating-colour `canStack` def.

## Consequences

- Canfield plays legally end to end and conserves all 52 cards. It is a hard
  patience game (about one deal in thirty is winnable), so under naive play most
  deals run to the move bound — a documented exception like klondike, freecell,
  spider, yukon, baker's dozen and forty thieves.
- The `wrap` foundation option is reusable by any future game with wrapping
  foundations; the `flipTop` deal param by any game with a turned reserve.
- The reserve is the first solitaire zone that is a face-down pile with a
  playable top; it opens the way for the remaining reserve-based patience games.