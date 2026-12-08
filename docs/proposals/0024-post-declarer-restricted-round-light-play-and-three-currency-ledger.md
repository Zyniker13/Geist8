# 0024 — Post-declarer seat-restricted round, light play, and three-currency running ledger (Preferans)

**Status:** proposal for M16. Targets the blocker recorded in
`inputs/docs/decisions/0024-preferans-blocked-whist-round.md`
(Preferans blocked: the whist decision round, play-in-the-light, and the three-tier scoring ledger are not expressible).

## Problem

Preferans (Russian Preference) is a preference / auction trick game. Its defining features are three independent blockers:

1. **The whist decision round.** After the declarer is set and the talon played, each defender in turn chooses to whist or pass (and, for a 6/7-trick contract, the second defender may instead half-whist). The joint outcome of those choices determines the hand's shape: neither whists → declarer wins automatically with no trick-play; one whists → that whister may play in the light and only they score; both whist → both score, with the quota and dump penalties applied.
2. **Play in the light.** A single whister plays from both defenders' hands, displayed face-up (as in contract bridge), and only the whister scores.
3. **The three-tier scoring ledger.** Preferans keeps three separate running ledgers — whist points (×1, per-defender-trick payments from declarer to the whister(s)), pool points (×10, declarer's make), and dump points (×10, undertrick penalties, distributed among whisters) — with per-trick inter-player payments and a defender quota (4/2/1) whose failure triggers a second make/fail scoring on top of the declarer's.

## The idiom

Three new mechanics:

- **`auction.postDeclarerRound`** — a second decision round restricted to the non-declarer seats, after the declarer is fixed, whose per-seat choices select the hand shape (auto-win / single-whister / double-whister).
- **`trick.lightPlay`** — a two-seat combined-hand play: one seat plays both opponents' hands simultaneously, displayed face-up, with only the whister scoring.
- **`score.runningLedger`** — a multi-currency running ledger (whist / pool / dump) with per-trick inter-player payments and a second defenders' quota contract (make/fail) layered on the declarer's.

## What is and is not unblocked

- **Unblocked:** Preferans via all three features. Its expressible core (Piquet 32 deck, 10-card deal, 6–10 trick-plus-suit bid ladder, declarer talon, follow-suit trick play, make/set scoring) already works.
- **Not unblocked:** other games whose defining features are post-declarer seat-restricted rounds, combined-hand light play, or multi-currency running ledgers.

## Alternatives considered

- **`auction.rounds`.** Rejected: it is a turn-order cycle over all seats ending on an `endWhen`; no post-declarer round restricted to the non-declarer seats whose joint outcome selects the hand shape.
- **Single-card trick play.** Rejected: light play is one seat playing two hands at once.
- **Single final-score model.** Rejected: the ledger is multi-currency, per-trick, and layered with a second quota contract.

## Consequences

- Needs a schema delta and engine changes in the auction, trick-play and score paths. No rulesets land until it is accepted.
- Distinct from M15's `auction.numericBid` (Pedro's 7–14 fixed ladder is expressible; only Bid Euchre's two-part idiom shares that blocker class) and from M16 proposals; no cascading dependency.
- Do not tag v0.2.0 over this proposal — it is for maintainer review.
