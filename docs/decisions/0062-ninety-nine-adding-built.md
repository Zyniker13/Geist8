# 0062 — Ninety-Nine (Adding Game)'s running pile is expressible: `pile.adding` (decision 0026)

## Context

Ninety-Nine (Adding Game, catalogue 0026) was recorded as blocked on its
non-monotonic, player-chosen running total — the cribbage `count-play`
mechanic's total only ever increases and its `valueOf` is a deterministic
per-card value, so the Ten-reduces, King-sets-99, and Ace/Ten choice have
no idiom. The ROADMAP's 2026-12-08 correction says to build rather than
defer, and the standing goal requires a real attempt before a game stays
blocked.

## Finding

The running total is a **mutable variable with per-card transition rules**,
not a sum — so it needs its own mechanic, `pile.adding`
(`parlorlab/adding.py`), not a `count-play` extension:

- The total lives in `mech["pile"]["total"]` and each card play computes the
  new total by rank: plain cards add their pip, the Ace adds 1 or 11 (the
  move carries the chosen `total`), the Ten adds or subtracts 10 (chosen),
  the Nine is zero, the Four is zero **and flips `direction`**, the King
  sets 99.
- A card is playable only when some resulting total stays within 0..99; a
  seat with no playable card lays down and loses a penny.
- The `direction` (+1/−1) is the engine's first reverse-direction turn
  order; `_next_turn` steps by it and skips seats that are out or laid down.
- Pennies are a `seatMatch` variable; a seat with 0 pennies drops out, so
  the active set shrinks mid-hand. The match ends when at most one seat
  holds pennies.
- The stock reshuffles into a new pile when empty (the total unchanged).

This is a general mechanic: any "keep a running total under a limit, with
per-card transitions and elimination" game can use it by declaring its rank
transitions.

## Decision

Build `pile.adding` as a general mechanic, ship
`proposed-rulesets/0026/ninety-nine-adding.ruleset.json` on it, and record
decision 0026's blocker as surmounted. The deck, deal, stock, pip values,
the over-99 test, the stock reshuffle, and the match structure were already
expressible; the total, the direction, and the elimination were the three
blockers, and all three are built.

## Consequences

- Ninety-Nine (Adding) plays end-to-end: deal, the pile with the
  Ace/Ten/King/Four/Nine transitions, the direction reversal, the penny
  economy, and the multi-hand elimination match.
- The reverse-direction turn order is now available to any future mechanic.
- Under uniform random play the pennies drain to zero (random players lay
  down constantly), so the match ends with no clear winner — the
  naive-policy shape; the mechanics are rule-exact.
- Tests: `tests/test_adding.py` (7). Playtest: see STATUS.md.