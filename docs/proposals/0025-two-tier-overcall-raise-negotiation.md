# 0025 — Two-tier overcall/raise negotiation (Ninety-Nine premium declare/reveal)

**Status:** proposal for M16. Targets the blocker recorded in
`inputs/docs/decisions/0025-ninety-nine-trick-blocked-premium-round.md`
(Ninety-Nine (Trick Game) blocked: the premium declare/reveal round is an out-of-turn conditional negotiation).

## Problem

Ninety-Nine (Trick Game)'s defining feature is the **premium declare/reveal round** (Parlett §Premium). At the start of play, in turn order (left of dealer first):

- each player may pass, **declare** (turn their bid-cards face-up), or **reveal** (turn the bid-cards up and expose their whole hand);
- **only one player may declare or reveal**;
- a **reveal overcalls a declare regardless of position**;
- an earlier player who has declared may **raise to a revelation** in response to a later reveal.

This is a two-tier (declare < reveal), out-of-turn, conditional overcall/raise negotiation restricted to one winner.

## The idiom

**`premium.overcallRaise`** — a turn-order negotiation over the seats in priority order (left of dealer first) where each seat may pass, declare or reveal; only one seat may declare or reveal; a later reveal overcalls an earlier declare regardless of position; and the earlier declarer may raise to a revelation in response.

## What is and is not unblocked

- **Unblocked:** Ninety-Nine (Trick Game) via the premium round. Its expressible core (36-card deck, 12-card deal, bid-cards face-down with bid derived from suit composition, trump-from-previous-deal cross-deal state, trick play, three-part scoring with match.score target check) already works.
- **Not unblocked:** other games whose defining features are two-tier overcall/raise negotiations.

## Alternatives considered

- **`auction.ladder` / `auction.rounds`.** Rejected: turn-order cycle ending on `endWhen`; no single-seat overcall/raise with tier priority and a raise-in-response rule.
- **Two sequential auction rounds.** Rejected: the two tiers are interleaved in one pass (a later reveal must overcall an earlier declare regardless of position, and the former may raise) — not two separate rounds.
- **`score.orderBonus`.** Rejected: the premium is a negotiation, not a score-phase effect.

## Consequences

- Needs a schema delta and engine changes in the auction/deal-start phase. No rulesets land until it is accepted.
- Distinct from M15/M16 proposals; no cascading dependency.
- Do not tag v0.2.0 over this proposal — it is for maintainer review.
