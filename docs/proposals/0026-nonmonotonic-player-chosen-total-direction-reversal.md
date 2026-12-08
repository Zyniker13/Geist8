# 0026 — Non-monotonic, player-chosen running total + direction reversal + elimination/economy (Ninety-Nine Adding Game)

**Status:** proposal for M16. Targets the blocker recorded in
`inputs/docs/decisions/0026-ninety-nine-adding-blocked-nonmonotonic-total.md`
(Ninety-Nine (Adding Game) blocked: the running pile total is non-monotonic and player-chosen).

## Problem

Ninety-Nine (Adding Game)'s defining feature is the **running pile total**:

- The player plays one card and calls the new total; jacks and queens count as 10; 9 counts as zero.
- **Ace** increases by 1 or 11 (player's choice); **Ten** increases or reduces by 10 (player's choice); **King** sets the total to 99; **Four** leaves the total unchanged but reverses the direction of play; **Nine** leaves the total unchanged and play passes to the next player in turn.
- The total is non-monotonic and player-chosen: it can be reduced, set, and carry a player-chosen sign or magnitude.

Two further independent blockers:

- **Direction reversal (the Four)** — the turn order reverses (clockwise ↔ counter-clockwise) until another Four is played; the `count-play` mechanic has a fixed turn sequence.
- **Per-seat elimination and coin economy** — a player who cannot play lays down their hand and loses a penny; a player with no pennies drops out; the active seat set shrinks mid-hand; the match runs over repeated hands until one player holds all the pennies.

## The idiom

Three new mechanics:

- **`count.total`** — a non-monotonic, player-chosen running total: per-turn, player-chosen sign or magnitude, a "set total to X" operation, and a total that can decrease (in place of the monotonic additive `count-play`).
- **`turn.direction`** — a running play-direction flag that reverses the seat order on a Four and restores it on the next Four.
- **`match.elimination`** — a per-seat elimination with a per-seat coin economy across a multi-hand match, where the active seat set shrinks mid-hand and the match ends when one seat holds all the coins.

## What is and is not unblocked

- **Unblocked:** Ninety-Nine (Adding Game) via all three features. Its expressible core (French 52 deck, 3-card deal, face-down stock with draw-to-replenish, pip-value `valueOf`, over-99 test, stock-exhaustion reshuffle, per-seat coin counter with match end check) already works.
- **Not unblocked:** other games whose defining features are non-monotonic player-chosen totals, direction reversal, or per-seat elimination/coin economies.

## Alternatives considered

- **Reuse `count-play`.** Rejected: `valueOf` is a deterministic per-card expression and the total only increases; cannot express sign/magnitude choice, set-to-99, or a decrease.
- **`go` for elimination.** Rejected: cribbage's `go` is a two-player "say go, the opponent continues", not a multi-seat elimination with a per-seat coin counter and multi-hand match.
- **`match`-scope flag for direction.** Rejected: a running flag alone cannot flip a fixed turn sequence.

## Consequences

- Needs a schema delta and engine changes in the count-play, turn-order and match paths. No rulesets land until it is accepted.
- Distinct from M15/M16 proposals; no cascading dependency. Distinct from decision 0025 (Two-tier overcall/raise — note: the two Ninety-Nine games share only the name).
- Do not tag v0.2.0 over this proposal — it is for maintainer review.
