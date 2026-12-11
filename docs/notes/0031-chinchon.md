# 0031 — Chinchón

## The game

Chinchón is a Spanish rummy game on the 40-card pack (1-7 plus the court cards
per suit). Seven cards are dealt to each player; one is turned up as the start of
the discard pile and the rest is the stock. On a turn a player draws the top of
the stock or the discard, melds any sets and runs it can, and discards one card.
The catalogue-defining feature is the **chinchón**: a player who lays down a run
of **seven** consecutive cards of one suit wins the game at once. Otherwise, when
the stock is exhausted, the player with the lowest deadwood scores the difference.
The first player to reach the target (forty by default) wins.

## Why it was blocked, and how it is built

`inputs/docs/decisions/0031-chinchon-blocked-run-of-seven-auto-win.md` recorded
that the chinchón (a run of 7 wins) needs a predicate over the *structure* of the
melds, which the `end.when` expression cannot inspect — the same blocker class as
Klaverjassen's roem (0007) and Escoba's complement capture (0010), both of which
this lab has since unblocked with a general primitive.

The fix is a `goOut.when: "runOf"` condition in `melding.turn`
(`docs/decisions/0053-chinchon-run-of-n-go-out.md`): a player whose meld zone
holds `run` consecutive same-suit ranks (the `RANKS` ladder, aces low, no wrap)
goes out and wins the deal. `meldKind()` exposes the winning meld's kind so the
score effect can tell a chinchón win from a gin or knock win.

## The ruleset

`proposed-rulesets/0031/chinchon.ruleset.json`:

- deck: `french-52` minus the 8, 9 and 10 (the 40-card Spanish pack);
- deal: seven to each player, one face up to start the discard;
- play: `melding.turn` with sets and runs, `goOut.when: "runOf"`, `goOut.run: 7`;
- score: a chinchón scores the whole hand; otherwise the lowest deadwood scores
  the difference;
- end: first player to reach `options.target` (forty).

## Playtest

1,000 games, seed 1: **1,000/1,000 finished, clean**.