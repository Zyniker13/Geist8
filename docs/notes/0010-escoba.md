# 0010 — Escoba (Escoba de Quince)

## The game

Escoba is a Spanish fishing/capture game on the 40-card Spanish pack (1-7 plus
the court cards per suit; capture values 1-7 face, sota/jack 8, caballo/queen 9,
rey/king 10, ace 1). Three cards are dealt to each player and four are turned up
on the table; the rest is the stock. On a turn a player plays one card to the
table, which captures any set of table cards which **together with the played
card add up to fifteen**. A capture that empties the table is a sweep (escoba).
The four fixed points (most cards, most coins, the seven of coins, the setenta)
and the sweeps score, and the first side to twenty-one points wins.

## Why it was blocked, and how it is built

`inputs/docs/decisions/0010-escoba-blocked-complement-capture.md` recorded that
Escoba's defining capture is a **complement to a fixed target** (the played card
plus the captured set must total 15), which the DSL's only evidenced capture
mode — Scopa's `singleOrSetSum` (a set summing to the played card's own value) —
cannot express.

The fix is a `capture.match: "complement"` mode in `fishing.capture`
(`docs/decisions/0050-capture-complement-mode.md`): with `capture.target: 15`,
the table target a played card of value v captures is `15 - v`, so the played
card plus the captured set total 15. The default (no `match`) keeps Scopa's
behaviour.

## The ruleset

`proposed-rulesets/0010/escoba.ruleset.json`:

- deck: `french-52` minus the 8, 9 and 10 (the 40-card Spanish pack);
- deal: three to each player, four face up on the table;
- play: `fishing.capture` with `capture.match: "complement"`, `capture.target:
  15`, the staggered deal (refill three when hands are empty), and the
  last-capturer leftover;
- captureValue: 1-7 face, sota (J) 8, caballo (Q) 9, rey (K) 10, ace 1;
- score: sweeps, most cards, most coins;
- end: first side to reach `options.target` (twenty-one).

## Playtest

1,000 games, seed 1: **1,000/1,000 finished, clean**.