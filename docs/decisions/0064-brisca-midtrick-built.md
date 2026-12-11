# 0064 — Brisca's mid-trick seven exchange and arrastre are expressible: the trick-play `midTrick` block (decision 0009)

## Context

Brisca (catalogue 0009) was recorded as blocked on its two defining
features — the seven exchange and the arrastre — because both are mid-trick,
out-of-turn, conditional actions and the DSL's exchange mechanics are
discrete pre-trick phases while its trick-play predicates are static. The
ROADMAP's 2026-12-08 correction says to build rather than defer, and the
standing goal requires a real attempt before a game stays blocked.

## Finding

Both features are **out-of-turn calls offered during a trick**, gated by a
ruleset condition and resolved by a card move or a play restriction. They
fit one new block on trick-play, `midTrick` (`parlorlab/trick.py`):

- **`midTrick.exchange`** — offered to ANY seat whose `allowed` holds while
  a trick is being played (not only on the acting seat's turn). The seat's
  `give` cards leave its hand for a zone and its `take` cards come back;
  the `where(c, expr)` selector (decision 0049) names the cards (the seven
  of trumps). This is the seven-of-trumps exchange.
- **`midTrick.force`** — offered to the LEADER on their lead (an empty
  trick) holding the trigger card. The call sets `mech["midtrick_force"]`
  to a card-class expression; `_legal_cards` then gates every seat that has
  not yet played in the trick to cards matching it (their best trump), and
  the gate lifts when the trick ends (`_finish_trick` clears the flag). A
  seat void of the forced class is not forced to play a non-existent card.
  This is the arrastre.

One supporting engine change came with it: `_play_expr` (the
playAllowed/leadAllowed evaluator) binds the card as `card`, but the
arrastre's `forceExpr` and the `where()` convention write `c`. `_play_expr`
now binds **both** `card` and `c`, so a force expression may write either.
Before this, a `c.suit` force expression errored and `_play_expr` swallowed
the exception returning True — the gate silently allowed everything (a real
bug found while testing the arrastre).

## Decision

Build the `midTrick` block on trick-play, ship
`proposed-rulesets/0009/brisca.ruleset.json` on it, and record decision
0009's blocker as surmounted. The seven exchange and the arrastre are
expressible; Brisca ships with both.

## Consequences

- Brisca plays end-to-end: deal, the seven exchange mid-trick, the
  arrastre's forced trump play, point-trick play, and the 120/over-60
  scoring.
- The `midTrick` block is general: any game with a mid-trick, out-of-turn
  conditional action (an exchange or a forced-play call) can use it.
- The deck is the Spanish 40 per the catalogue's deck column (the
  Escoba/Tute precedent); decision 0009's "Italian 40" prose conflicts with
  its own consequence line, recorded in the notes.
- Tests: `tests/test_midtrick.py` (6). Playtest: see STATUS.md.