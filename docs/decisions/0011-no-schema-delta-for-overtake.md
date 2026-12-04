# 0011/0016 — No schema delta needed for forced overtake or the closed stock

## Context

Proposal 0011 (forced overtake) and 0016 (closing the stock) add new
trick-play *parameters*: `follow.mode`, `follow.when`, `closeStock`,
`drawAfterTrick.when`. The M4+ checklist expects a
`schema/proposed/NNNN-<mechanic>.schema.json` per mechanic.

The base JSON Schema (`inputs/schema/ruleset.schema.json`, checked in
this session) defines a phase's `params` as a bare open object
(`{"type": "object"}`) — mechanic parameters are validated by the
authoritative Swift `rules-cli validate`, not here. Decision 0006
reached the same finding for auction params (`allPass`, `rounds`):
they appear in no schema file, so no delta is possible.

## Decision

No `schema/proposed/0011-*.schema.json`. The existing checker run
(`scripts/check_proposed.py`) already validates the new rulesets
against the latest proposed schema (currently 0005's), and the new
parameters live inside unconstrained `params` objects.

## Consequences

- Tute/Schnapsen/Sixty-Six rulesets pass `check_proposed.py` as-is.
- The parameters' names and shapes are documented in
  `docs/proposals/0011-forced-overtake.md` and enforced by the
  interpreter's tests (`tests/test_overtake.py`) rather than by JSON
  Schema. If Parlor later tightens `params` per mechanic, the names
  are settled there from this proposal.
