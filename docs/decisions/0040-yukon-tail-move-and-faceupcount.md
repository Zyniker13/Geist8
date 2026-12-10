# 0040 — Yukon: the tail-move rule and the faceUpCount deal

## Context

The maintainer's 2026-12-08 correction (ROADMAP.md) un-blocks Yukon: it builds
four foundations by suit from the ace (not the "single suit-agnostic
foundation" decision 0038 recorded), and the correction directs that where
`solitaire.turn` cannot express a layout, the mechanism is added to the
interpreter with tests rather than the game recorded as blocked.

Yukon needs two things the solitaire mechanic did not have:

1. **A deal shape with per-column face-up counts.** Yukon deals seven columns
   of 1, 6, 7, 8, 9, 10, 11 with the top five cards of each column face up and
   the rest face down. The deal packet had `topFaceUp` (last card only) and
   `allFaceUp` (every card) but no way to turn a fixed number of top cards.
2. **The tail-move rule.** In Yukon any face-up card may move together with
   the cards on top of it; the cards below the moving card need not be in any
   order — only the moving card and the card it lands on must form a
   descending alternate-colour sequence. Klondike moves only same-suit
   descending runs; spider moves same-suit runs; neither expresses "any face-up
   card with an unordered tail".

## Decision

- **`faceUpCount` deal packet option** (`parlorlab/deal.py`): when present, the
  top N cards of each column are dealt face up and the rest face down. It is
  independent of `topFaceUp`/`allFaceUp` and takes precedence when set. The
  snapshot's Klondike, FreeCell and Spider deals are unchanged (they set none
  of the three).
- **`solitaire.turn` style `yukon`** (`parlorlab/solitaire.py`): `_yukon_moves`
  offers, for every face-up card of every column, a move of that card with its
  whole tail onto any column whose top is one rank higher in the opposite
  colour, or onto an empty column when the card is a king leading its tail;
  the column's top card may also go to a foundation. `_yukon_can_land` is the
  alternate-colour descending-sequence landing test; `_yukon_tail` is the
  face-up tail.
- **No foundation change.** Yukon's foundations are the ordinary one-run-per-
  suit ace-up foundations (`_foundation_ok` default), unlike Forty Thieves'
  two-per-suit.

## Consequences

- Yukon plays legally end to end and conserves all 52 cards. It is a hard
  patience game: a real win needs deep search, so under naive play it neither
  wins nor reaches a truly dead position — a documented exception like
  klondike, freecell, spider, baker's dozen and forty thieves.
- The `faceUpCount` deal option is reusable by any future game with a
  partially face-down column layout.
- The tail-move rule is the first solitaire move rule that moves an unordered
  group; it opens the way for the remaining fan/pack-style patience games if
  the maintainer later wants them.