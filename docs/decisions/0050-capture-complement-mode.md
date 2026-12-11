# 0050 — The capture `complement` match mode (Escoba's capture-to-15)

## Context

Escoba (catalogue 0010) is blocked by its defining capture rule: the card
played captures any set of table cards which, **together with the played card,
add up to 15** — a complement to a fixed target, not a set that sums to the
played card's own value. `inputs/docs/decisions/0010-escoba-blocked-complement-capture.md`
recorded that the only capture mode evidenced in the repo is Scopa's
`singleOrSetSum` (a played card captures an equal-value card or a set summing
to the played card's value), and no fixed-target complement mode could be
confirmed.

The ROADMAP's 2026-12-08 decision says to build the mechanics, not only
proposals. The capture mechanic (`parlorlab/capture.py`) computes the table
target a played card captures inline in `legal_moves`, so a complement mode is
a small, contained addition.

## Decision

Add a `capture.match: "complement"` mode to `fishing.capture`
(`parlorlab/capture.py`, `_capture_target`):

- the default (no `match`) keeps Scopa's behaviour — the target is the played
  card's own value;
- `capture.match: "complement"` with `capture.target: 15` (Escoba) makes the
  target `15 - value`, so the played card plus the captured set total 15.

`legal_moves` now routes both the single and the set matches through
`_capture_target`, so a complement ruleset offers the singles and sets summing
to the complement. Tests pin the mode (`tests/test_capture_complement.py`).

## Consequences

- Escoba's capture-to-15 is now expressible; the game can be built on the
  Spanish 40 deck with the staggered deal, the sweeps, the four fixed points
  and the 21-point target via the Scopa template plus the complement mode.
- The mode is general: any capture game whose target is a fixed constant minus
  the played card's value can use it.
- check.sh green (233 tests, 29 proposed rulesets OK).