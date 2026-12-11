# 0013 — Piquet

## The game

Piquet is a two-player, no-trump card game on the 32-card Piquet pack (7 through
ace per suit). Each player is dealt twelve cards with eight left as the talon. A
deal has three parts: each player discards cards and replaces them from the
talon; each player **declares** points for the best combination in each of four
categories; then the twelve tricks are played. The object is to score 30 in
declarations before the opponent scores anything (the **repique**, +60) and 30 in
declarations and play before the opponent scores anything (the **pique**, +30).

The four declaration categories:

- **Point** — the most cards in one suit; scores the count (ties broken by the
  face value of the suit's cards, court 10, ace 11).
- **Sequence** — the longest run of three or more consecutive cards in one suit
  (tierce 3, quart 4, quint 15, sixième 16, septième 17, huitième 18).
- **Set** — quatorze (four of a kind of ace/king/queen/jack/ten) 14, trio (three
  of those) 3.
- **Carte Blanche** — no ace or ten in the hand, 20.

Only the player with the better combination scores for a category; an exact tie
scores nothing for it.

## Why it was blocked, and how it is built

`inputs/docs/decisions/0013-piquet-blocked-repique-pique.md` recorded that the
comparative per-category declaration scoring and the order-dependent repique/pique
were not expressible. Decision 0051 found the comparative scoring is in fact
expressible with `hand(s)` folds and cross-hand comparisons; the remaining gaps
were a hand run-length, a discard-and-replace, and the repique/pique.

The fixes (`docs/decisions/0056-piquet-comparative-declarations-and-repique.md`):

- `runLength(cards, order, suit)` (`parlorlab/context.py`) — the longest run of
  consecutive ranks of a suit among cards under a declared order (the sequence
  declaration; the fold primitives cannot order a hand's ranks).
- `exchange.discardTo` `replaceFrom` (`parlorlab/discards.py`) — after
  discarding, draw the same number back from the talon, restoring the hand.
- The repique is a **state comparison**: declarations are scored at a fixed
  point (the `before` effects of the play phase), so "a player who scores 30
  before the opponent scores anything" is exactly `mine >= 30 && theirs == 0`.

## M19: the event-ordering primitive for the pique (`scoreOrder`)

The pique — 30 in declarations AND 30 in play, before the opponent scores any
play points — is genuinely order-dependent: play scoring happens trick by
trick, so "before the opponent scored" is about the *sequence* of events, not
a current-state snapshot. M19 builds that primitive (`docs/decisions/0065`,
`parlorlab/engine.py` + `parlorlab/context.py`):

- A ruleset declares a top-level `scoreOrder` block mapping a kind to a
  seatDeal score var (Piquet: `{"play": "trickPoints"}`).
- After every move, the engine records the tick (move counter) at which each
  seat's score for that kind first crossed zero, in `mech["score_order"]`.
- `scoredAt(seat, kind)` reads the tick (or None); `scoredBefore(seat, kind,
  other, kind2)` is true when the seat's kind score was recorded strictly
  before the other's.

The pique is then `declTotal(s) >= 30 && deal.trickPoints[s] >= 30 &&
scoredBefore(s, 'play', opp, 'play')` — a real event-ordering condition.
The `scoreOrder` top-level property needs a schema delta
(`schema/proposed/0019-score-order.schema.json`).

## The ruleset

`proposed-rulesets/0013/piquet.ruleset.json`:

- deck: `french-52` minus the 2-6 (the 32-card Piquet pack);
- deal: twelve to each player, eight to the talon;
- discard: `exchange.discardTo` with `replaceFrom: talon` (four each, the talon
  holding eight);
- declare: a `before` effect on the play phase comparing each category between
  the two hands and awarding it to the better combination;
- play: `trick-play`, no trump, follow suit, highest of the led suit wins;
- score: the declaration totals plus the trick points, plus the repique (+60)
  when a player scores 30 in declarations before the opponent scores anything;
- end: first player to reach `options.target` (100).

## Playtest

1,000 games, seed 1: **1,000/1,000 finished, clean**.