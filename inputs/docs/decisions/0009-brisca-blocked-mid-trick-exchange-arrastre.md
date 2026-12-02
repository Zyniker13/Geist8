# 0009 — Brisca is blocked: the seven exchange and arrastre are mid-trick, out-of-turn actions the DSL cannot express

- **Date:** 2026-12-01
- **Status:** accepted (blocker recorded; Brisca moved to Needs the Maintainer)

## Context

Brisca (Spanish brisca) is a point-trick game played with the **Italian 40** (baraja italiana: A, 10, K, Q, J, 9, 8, 7 per suit — the same base as Briscola; point values A=11, 3=10, K=4, Q=3, J=2, rest 0). Three cards are dealt to each player; the trump suit is set by the last card dealt (turned up), and the winner of the final trick draws it. Overtrumping is **not** obligatory — a player may voluntarily play a lower card (the "liars' game" aspect). Total points are 120; the side over 60 wins.

The catalogue entry (CATALOGUE.md:56) names the game by its **variant treatment**, not its core: "National deck and variant treatment, not a reskinned Briscola label." The two features that make Brisca distinct from Briscola are:

1. **The seven exchange.** If the turned-up trump card is above 7, any player who holds the 7 of that suit may exchange it for the trump card **at any time, even while a trick is being played**, provided that player has won at least one trick. If the trump card is 7 or below, it may be exchanged for the 2. This is a mid-trick, out-of-turn, conditional card swap.
2. **The arrastre.** A player holding the ace of trump may call "arrastro" when leading it; every player who has not yet played in that trick is then **forced to play their best trump** (or best card if void of trump). This is a mid-trick forced-play triggered by a call.

The DSL's exchange mechanics (`exchange.kitty`, `exchange.discardTo`, `exchange.pass`) are **discrete phases at fixed points** in the deal — they run before or between tricks, not mid-trick, and not out of turn. The trick-play `playAllowed` / `leadAllowed` predicates are **static** — they evaluate the current trick state but cannot be triggered mid-trick by a call to force a specific card. Neither the seven exchange (mid-trick, out-of-turn, conditional swap) nor the arrastre (mid-trick, call-triggered forced play) is expressible.

A first draft that dropped both variant features would be a reskinned Briscola (Spanish 40, point trick, trump by last card dealt, overtrump optional) — exactly what the catalogue entry says the game is **not**. Per the decision 0004/0005/0006/0007/0008 precedent, a partial that omits the catalogue-defining feature is not "done."

## Decision

Record **Brisca** as **blocked** under Needs the Maintainer, in a new class: a game whose defining features are **mid-trick, out-of-turn, conditional actions** (a card exchange and a forced-play call, both occurring during a trick and not on the acting seat's turn) cannot be expressed because the DSL's exchange mechanics are discrete pre-trick phases and its trick-play predicates are static. Do not commit a partial ruleset that drops the seven exchange and the arrastre.

This is distinct from the other blockers: 0004 (declarer post-bid card/suit choice), 0005 (card-based team definition), 0006 (out-of-turn auction calls), 0007 (trick-level combination detection), 0008 (two-seat auction negotiation). 0009 is about **mid-trick, out-of-turn, conditional actions during play** — the seven exchange and the arrastre. Brisca's Italian 40 deck, point values (A=11, 3=10, K=4, Q=3, J=2), trump by last card dealt, overtrump-not-obligatory (`follow.mustFollow: false`), the final-trick trump draw, and the 120-point / over-60 scoring **are** expressible via the Briscola template; the mid-trick exchange and forced-play call are the first and independent blocker.

## Consequences

- The Brisca catalogue entry stays open until the DSL supports **mid-trick, out-of-turn, conditional actions** — e.g. a mechanic where a card exchange can occur during a trick (triggered by a condition such as "the player holds the 7 of trump and has won a trick"), or where a call during a trick forces the remaining players to play a specific card.
- Other games whose defining features are mid-trick, out-of-turn, conditional actions (if any appear in later waves) are blocked the same way.
- The core Brisca (Spanish 40, point trick, trump by last card dealt, overtrump optional) is expressible and would be a valid ruleset on its own, but it is not the catalogue-defined game.
