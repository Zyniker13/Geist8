# 0009 — Brisca: the mid-trick seven exchange and arrastre built as `midTrick`

## What was built

Brisca (the catalogue's Spanish point-trick game, distinct from Briscola)
ships as `proposed-rulesets/0009/brisca.ruleset.json` on the new `midTrick`
block of trick-play (`parlorlab/trick.py`, decision 0064). The two features
that make Brisca not-a-reskinned-Briscola are both mid-trick, out-of-turn,
conditional actions:

- **The seven exchange** (`midTrick.exchange`): a player holding the seven
  of trumps may exchange it for the turned trump card **at any time, even
  mid-trick**, provided they have won at least one trick. The move is
  offered to ANY seat whose `allowed` holds (not only on the acting seat's
  turn); the `give` cards leave the hand for the turned-card zone and the
  `take` cards come back, using the `where(c, expr)` selector (decision
  0049) to name the seven of trumps.
- **The arrastre** (`midTrick.force`): a player holding the ace of trumps
  may call arrastre when **leading** it; every player who has not yet
  played in that trick is then forced to play their best trump (or best
  card if void). The call is offered to the leader on their lead (an empty
  trick); it sets `mech["midtrick_force"]` to a card-class expression, and
  `_legal_cards` gates every not-yet-played seat to cards matching it. The
  gate lifts when the trick ends.

## The card binding

`_play_expr` (the playAllowed/leadAllowed evaluator) binds the card as
`card`; the arrastre's `forceExpr` and the `where()` selector convention
write `c`. `_play_expr` now binds **both** `card` and `c` to the card, so a
force expression may write either. (Before this, a `c.suit` force expression
errored and `_play_expr` swallowed the exception returning True — the gate
silently allowed everything.)

## The deck

The catalogue's deck column says **Spanish 40** (french-52 minus the 8, 9,
10 — the Escoba/Tute precedent); decision 0009's prose says "Italian 40" but
its own consequence line says "Spanish 40". The catalogue is authoritative
for the deck, so Brisca uses the Spanish 40 (A, 10, K, Q, J, 9, 8, 7 would be
Italian; Spanish drops the 8 and 9 and keeps the 10 as the highest pip after
the courts). Point values: ace 11, three 10, king 4, queen 3, jack 2, rest 0.

## Simplifications

- The seven exchange's "provided that player has won at least one trick"
  condition is read from `deal.tricksWon[seat] >= 1`.
- The arrastre forces "best trump" via the `forceExpr` card class
  (`c.suit == trumpSuit()`); a seat void of trump is not forced to play a
  non-existent trump (the gate lifts and they play any card).
- Brisca is 2–4 players; the reference interpreter plays the 4-player
  partnership-less form (each player scores their own tricks). The
  partnership form is a variant (decision 0002).

## Verification

- `tests/test_midtrick.py`: 6 tests — the exchange is offered out of turn
  when the condition holds, the exchange swaps the card and keeps the hand
  size, the arrastre is offered to the ace-holder on their lead, the arrastre
  is not offered mid-trick to a non-leading seat, the arrastre forces the
  remaining seats to play trump, and a void seat may play anything.
- `scripts/check_proposed.py`: OK.
- End-to-end probe: 39 seeds, 17 seven-exchanges and 8 arrastres fired under
  random play; games finish.
- 1,000-game playtest: see STATUS.md.