# 0006 — No proposed schema for 0004: auction round params are already free-form

- **Date:** 2026-12-04
- **Status:** accepted

## Context

M6's milestone template asks for `schema/proposed/NNNN-….schema.json` per
mechanic. Proposal 0004 adds `rotateTo`, `skipWhen` and round-level
`allPass` to `auction` phase params (and `rounds[].allPass`), and the
engine work is shipped (f5dc7f3, d0d7543).

The base JSON Schema (`inputs/schema/ruleset.schema.json`) constrains a
phase's `params` as a bare `{"type": "object"}` — open content — and the
snapshot checker validates only the effect-bearing keys it knows
(`effects`, `before`, `after`, `onCardPlayed`, `onTrickEnd`, `then`).
Auction-round keys are never enumerated, so `rotateTo`/`skipWhen`/`allPass`
validate with no schema change. Verified: both M6 rulesets pass
`scripts/check_proposed.py` against 0005's proposed schema unchanged, and
the same file with no delta.

Compare 0005 (card-based partnerships), which did need a proposed schema
because `players.teams: "assigned"` extends an *enumerated* property the
base schema constrains to `none`/`partnershipOpposite`.

## Decision

Ship 0004 without a `schema/proposed/0004-….schema.json`. The milestone's
"schema delta" deliverable is satisfied by the recorded no-op: the change
lives entirely inside already-free-form params, and the proposed-schema
checker run in CI covers the new rulesets. A future proposal that
enumerates auction params (tightening the schema) would revisit this.

## Consequences

- `check_proposed.py` keeps resolving to `schema/proposed/`'s latest file
  (0005's), which validates 0004/0020 rulesets — no loader change.
- The 0004 proposal text already documents the free-form reasoning; this
  record is the milestone-level decision trail for "no schema file".
