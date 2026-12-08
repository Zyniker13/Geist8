# 0027 — Mid-game conditional knock, immediate declare-on-threshold, and per-seat life elimination (Thirty-One Scat)

**Status:** proposal for M16. Targets the blocker recorded in
`inputs/docs/decisions/0027-thirty-one-scat-blocked-knock-lives.md`
(Thirty-One (Scat) blocked: the knock, the immediate declare-31, and the per-seat life/penny elimination are not expressible).

## Problem

Thirty-One (Scat)'s defining features are three independent blockers:

1. **The knock.** A player may, at the start of their turn, knock — a mid-game, player-chosen, conditional phase transition that ends the deal and gives each other player one final draw-and-discard turn before the hand is revealed and scored. The DSL's `draw.turn` supports a `knock` param that ends the deal immediately — there is no param for a "final round" / "one more turn each" after the knock.
2. **The immediate declare-31.** A player who achieves 31 must show their cards immediately and claim victory (all other players lose a life); a player who has 31 and does not declare it as soon as they make it cannot claim it later (an undeclared 31 counts as 30). This is a player-initiated, mid-game, conditional deal-end gated on a hand-value threshold, with a failure penalty.
3. **The per-seat life/penny elimination.** Each player begins with three pennies; losing a life spends one, a sole-lowest knocker spends two, and a player with no pennies left is "on the county" and is out of the game if they lose again. The match runs over repeated hands until only one player has not been eliminated. The DSL has no per-seat elimination (a seat dropping out of the active set mid-match) and no "last player not eliminated wins" end condition.

## The idiom

Three new mechanics:

- **`draw.turn.knock.finalRound`** — a knock param that stops the normal turn cycle, runs exactly one more turn for every other seat, then scores (a player-initiated conditional phase transition with a final round).
- **`score.immediateDeclare`** — a player-initiated, mid-game, threshold-gated declare-on-achieving-score with a failure penalty (an undeclared 31 is downgraded to 30 and its holder loses).
- **`match.elimination`** — a multi-seat per-seat coin economy across a multi-hand match with a "last player not eliminated wins" end condition.

## What is and is not unblocked

- **Unblocked:** Thirty-One (Scat) via all three features. Its expressible core (French 52 deck, 3-card deal, face-down stock, draw/discard turn, hand-value `def`, lowest-hand comparison, stock-exhaustion continuation) already works.
- **Not unblocked:** other games whose defining features are player-initiated conditional knocks with a final round, immediate declare-on-threshold, or per-seat life/coin elimination.

## Alternatives considered

- **`knock: true` (endsDeal).** Rejected: ends the deal immediately; no "one more turn each" final round.
- **Single `when` in `end`.** Rejected: cannot express a per-seat, per-turn "declare now or lose the claim" obligation with a late-claim penalty.
- **Single-`when` end model.** Rejected: cannot express a per-seat elimination (a seat dropping out mid-match) or a "last player not eliminated wins" end condition.

## Consequences

- Needs a schema delta and engine changes in the draw, score and match paths. No rulesets land until it is accepted.
- Distinct from M15/M16 proposals; no cascading dependency. Note that the elimination/economy mechanic is shared in shape with Ninety-Nine (Adding) decision 0026 — the same `match.elimination` idiom covers both.
- Do not tag v0.2.0 over this proposal — it is for maintainer review.
