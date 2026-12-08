# 0031 — Structural meld predicate for the chinchón (run of 7) (Chinchón)

**Status:** proposal for M16. Targets the blocker recorded in
`inputs/docs/decisions/0031-chinchon-blocked-run-of-seven-auto-win.md`
(Chinchón blocked: the chinchón (a run of 7 cards) is not expressible).

## Problem

Chinchón's defining feature is the **chinchón**: a player who makes a run of **7 cards** wins the game automatically. The DSL's `melding.turn` only supports fixed go-out conditions — `goOut.when: "wholeHandMelded"` and `knock.maxDeadwood` — and the `end.when` expression can only reference aggregate score variables, not the **structure** of the melds (e.g. "a run of length ≥ 7 exists").

## The idiom

**`meld.structure`** — a structural-meld predicate that can reference the structure of the hand's melds (a run of length ≥ N exists, a set of size ≥ N exists, etc.), not just the total deadwood.

## What is and is not unblocked

- **Unblocked:** Chinchón via the chinchón. Its expressible core (Spanish 40/48 deck, 7-card deal, up card + stock, draw/discard turn, sets 3+ / runs 3+, deadwood scoring, running total to target, lowest wins) already works.
- **Not unblocked:** other games whose defining features are set-pattern predicates over a hand's melds.

## Alternatives considered

- **`knock.maxDeadwood`.** Rejected: a numeric deadwood threshold is not a "run of ≥7 exists" structural predicate.
- **`end.when` on score.** Rejected: can only reference aggregate score variables, not the structure of the melds.

## Consequences

- Needs a schema delta and engine changes in the meld/end paths. No rulesets land until it is accepted.
- Distinct from M15/M16 proposals; no cascading dependency. Same blocker class as Klaverjassen roem (0007) and Escoba complement-capture (0010) — a structural pattern predicate the DSL does not evidence.
- Do not tag v0.2.0 over this proposal — it is for maintainer review.
