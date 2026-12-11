# 0026 — Ninety-Nine (Adding Game): the running pile built as `pile.adding`

## What was built

Ninety-Nine (Adding Game, catalogue 0026) ships as
`proposed-rulesets/0026/ninety-nine-adding.ruleset.json` on the new
`pile.adding` mechanic (`parlorlab/adding.py`, decision 0062). The pile's
total is a **mutable, non-monotonic** variable, not a sum — the one thing
the cribbage `count-play` mechanic cannot express (its total only ever
increases, `valueOf` being a deterministic per-card value):

- a plain card (2..8, J, Q) adds its pip value (J/Q = 10);
- an **ACE** adds 1 or 11, at the player's choice (the move carries the
  resulting `total`);
- a **TEN** adds or subtracts 10, at the player's choice;
- a **NINE** changes nothing;
- a **FOUR** changes nothing and **reverses the direction of play**;
- a **KING** sets the total to 99.

A seat with no playable card (nothing keeps the total within 0..99) lays
down its hand and loses one penny; a seat with no pennies drops out of the
match. The hand ends when every active seat has laid down; the match runs
over repeated hands until at most one seat holds pennies. After each play
the seat draws the top of the stock (the hand size stays 3); when the stock
is empty the pile is shuffled into a new stock (the total is unchanged).

## The direction reversal

The `pile` mech carries a `direction` (+1 / −1); `_next_turn` steps by the
current direction and skips seats that are out or have laid down. A Four
flips the direction. This is the first reverse-direction turn order in the
engine — `count-play` and every turn mechanic before it had a fixed
sequence.

## The penny economy and elimination

Pennies are a `seatMatch` variable (each seat's own count, initial 5). A
lay-down decrements the actor's pennies; a seat with 0 pennies is no longer
active, so the active set shrinks mid-hand. The match end check is
"at most one seat holds pennies" — the last player with pennies wins (the
`<= 1` form also terminates the degenerate all-zero case under naive play).

## Simplifications

- The 2-deck / 3-penny form for more than 4 players is not modelled (the
  checker validates every declared player count against one deck, so the
  ruleset declares 2–4). The named variants (interchanged Nine/King,
  interchanged Four/Nine, Ten-always-reduces, the two-player Four-repeats
  rule) are deferred to M6 as separate files (decision 0002).
- Under uniform random play the pennies drain to zero across all seats
  (random players lay down constantly), so the match ends with no clear
  winner — the naive-policy shape; the mechanics are rule-exact.

## Verification

- `tests/test_adding.py`: 7 tests — the first turn is left of the dealer,
  a plain card adds its pip, the Ten can reduce, the King sets 99, the
  Nine/Four leave it unchanged, the Four reverses the direction, and a
  lay-down costs a penny.
- `scripts/check_proposed.py`: OK.
- End-to-end probe: three seeds finish in ~4 deals.
- 1,000-game playtest: see STATUS.md.