# 0038 — Aces Up

## The game

Aces Up is a simple discard-and-deal patience game for one player. The aim is
to end with only the four aces left on the tableau.

## Standard form built here

- **Deal:** four cards face up in a row (one per pile); the remaining forty-
  eight form the stock.
- **Discard:** when two or more pile tops share a suit, discard all but the
  highest-ranked card of that suit (aces rank high); repeat until no same-suit
  pair of tops remains.
- **Fill:** whenever a pile is empty, the top card of another pile may be
  moved into it — but only when the fill progresses (the moved card creates a
  same-suit pair among the tops, enabling a further discard); a pointless
  shuffle between piles is never offered, so the deal always terminates.
- **Deal more:** when no cards can be moved or removed, deal the next four
  cards face up onto the piles and repeat.
- **End:** the deal is over when the last four cards have been dealt and no
  move or removal remains; the fewer cards left in the tableau, the better —
  winning leaves only the four aces (a score of 48 discarded).
- **Match:** nine deals by default (`options.holes`, 1–18); the player with the
  fewest total cards left across the deals wins.

## Sources

- Wikipedia: Aces Up — https://en.wikipedia.org/wiki/Aces_Up
- Igloo Books, *50 Card Games* (2018), "Four Ace Patience" p.8 —
  ISBN 9781784409852

## Variants left out

- The challenging variant where only the aces may be moved onto an empty pile
  (completable roughly once in 270 games).

## Mechanic

`solitaire.turn` with `style: acesUp` in `parlorlab/solitaire.py`
(`legal_aces_up_moves`, `_aces_up_discards`, `_aces_up_fill_progress`):
discard same-suit lower tops (aces high), fill empty piles only when the fill
progresses, and deal the next four when no other move remains. No foundation,
no stock cycling — a pure discard-and-deal loop.

## Playtest

1,000/1,000 seeded deals finished clean — every deal ends with the stock
exhausted and no move left, scored by the cards left in the tableau. The M13
"clean" criterion met for Aces Up (a real finish, not a documented exception).