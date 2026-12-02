# 0012 — Mus is blocked: the vying/showdown mechanic (compare hands in four categories and award points) is not in the DSL, and the envite/órdago are out-of-turn challenges

## Context

Mus (catalogue: `docs/CATALOGUE.md:61`) is a Spanish 40-card, four-player partnership **vying** game. Each player is dealt five cards (plus the "mus" — an extra card drawn from the pack when a player holds a king, which can be passed to a partner). Then, in strict order, the players bet on four hand categories — **Grande** (highest hand), **Chica** (lowest hand), **Pares** (best pair), **Juego** (highest total of card point values) — and after all four betting rounds a **showdown** compares the hands and awards the points. The betting has two out-of-turn moves: the **envite** (a player who has bet on a category can challenge the others to double or fold) and the **órdago** (a player who has not yet bet on a category can double the standing bet and force the others to follow or fold). The first team to 40 points wins a game.

## Decision

Mus is recorded as **blocked** under Needs the Maintainer. Two independent blockers:

1. **No vying/showdown mechanic.** The DSL's phase mechanics are `deal`, `trick-play`, `count-play`, `score` and `show`. None of them compares two or more hands and awards points based on hand strength. Mus's core — deal hands, bet on four categories, then a showdown that compares each player's hand in each category and awards the (possibly doubled) points to the winner — is a vying mechanic the DSL does not evidence. `show` reveals cards; it does not rank hands or award points.
2. **The envite and órdago are out-of-turn challenges/doubles.** A player who has not yet acted on a category can double the standing bet and force the others to follow or fold. The DSL's auction mechanics (`auction.ladder`, `auction.rounds`) are strictly turn-based with no interrupt/out-of-turn concept — the same blocker class as Coinche's out-of-turn coinche (decision 0006).

## Consequences

- Mus is not built in M4; it is listed under Needs the Maintainer in `STATUS.md`.
- A vying/showdown mechanic (deal hands → per-category betting with out-of-turn doubles → showdown that ranks hands and awards points) would be needed, along with the mus (extra-card) deal rule.
- The Spanish 40 deck (french-52 minus 8/9/10) and the card point values (ace 10, three 10, king 10, horse 7, sota 6, 7 5, 6 4, 5 1) are expressible; the vying mechanic and the out-of-turn doubles are the blockers.
