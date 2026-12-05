# 0017 — No schema delta for fractional scoring

## Context

Tressette's fractional card values and per-deal floor were recorded as blocked (0017) on the claim that the DSL could not compute them.

## Decision

No schema delta. Card values are stored as integer thirds in the ruleset (`cardValue` returns thirds), the last trick adds 3 thirds to its winner's side at trick end, and the per-deal whole-point score is `deal.trickPoints[t] / 3`. Integer floor division in the DSL (`/`) does the per-deal discard.

## Consequences

- Tressette plays end to end (proposed-rulesets/0017/tressette.ruleset.json).
- The next consumer of "fractional" scoring should not re-read the blocked record; integer thirds + floor is the working idiom.
