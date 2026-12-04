# 0006 — No schema delta needed for out-of-turn auction calls (anyTime)

## Context

Proposal 0006 (out-of-turn auction calls) adds one optional block on the
`auction.rounds` params — `anyTime: {calls: [...], closes, after}` — where
`calls[]` reuse the existing call shape (`id`, `allowed`, `sets`,
`param`/`paramTo`, `rule`). The M4+ checklist expects a
`schema/proposed/NNNN-<mechanic>.schema.json` per mechanic.

The base JSON Schema (`inputs/schema/ruleset.schema.json`) defines a
phase's `params` as a bare open object — mechanic parameters are validated
by the authoritative Swift `rules-cli validate`, not here. Decisions
0006-no-schema-delta-for-0004 and 0011-no-schema-delta-for-overtake
reached the same finding for auction params and trick-play params
respectively: they appear in no schema file, so no delta is possible.

## Decision

No `schema/proposed/0006-*.schema.json`. The existing checker run
(`scripts/check_proposed.py`) already validates the coinche ruleset
against the base schema plus deck composition, and the `anyTime` block is
params content the base schema deliberately does not constrain.

## Consequences

- The coinche ruleset is valid per the same standard as every other
  proposed ruleset (check_proposed OK, 12/12 files).
- The real validation of `anyTime` is behavioural: the engine either
  offers the call out of turn, runs its `sets` without advancing the
  rotation, and honours `closes`/`after`, or it does not — pinned by
  `tests/test_anytime_calls.py`.
- If Parlor later adds typed mechanic-param schemas, this block is the
  first candidate for an `anyTime` keyword there; the proposal text
  already specifies it in enough detail to transcribe.
