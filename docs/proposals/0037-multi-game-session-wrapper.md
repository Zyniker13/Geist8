# 0037 — Multi-game session wrapper (Michigan / Tripoli three-part session)

**Status:** proposal for M16. Targets the blocker recorded in
`inputs/docs/decisions/0037-michigan-tripoli-blocked-three-part-session.md`
(Michigan / Tripoli blocked: the base form is a three-part session).

## Problem

Michigan / Tripoli's defining feature is the **three-part session**: a single session is made up of three distinct games played back to back, each with its own deal pattern and stop combinations, and the overall winner is determined by the combined result of all three parts. A ruleset describes one game — a single `setup`, a sequence of `phases`, and one `end` condition — so the wrapper is not expressible.

## The idiom

**`session`** — a top-level wrapper that composes N distinct games in sequence (each with its own `setup`/`phases`), whose `end` resolves the overall winner from the combined results of all the parts.

## What is and is not unblocked

- **Unblocked:** Michigan / Tripoli (base, three-part session) via the session wrapper. The deck and each individual stops part are expressible; only the three-part session is the blocker.
- **Not unblocked:** other multi-game session structures.

## Alternatives considered

- **Three chained rulesets.** Rejected: each ruleset resolves its own winner; there is no combinator for the overall result of all three parts.
- **A single game with three "phases".** Rejected: the three parts are distinct games (different deal patterns and stop rules), not phases within one game.

## Consequences

- Needs a schema delta and engine changes at the top level. No rulesets land until it is accepted.
- Distinct from M15/M16 proposals; no cascading dependency. Same blocker class as the real-time races (0032–0034) and the bluff loop (0035) — a multi-game session structure, not timing or bluffing.
- Do not tag v0.2.0 over this proposal — it is for maintainer review.
