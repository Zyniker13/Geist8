# 0045 — Candidate additions live in their own catalogue section

- **Date:** 2026-12-12
- **Status:** proposed (takes effect if the change that adds section 7 is merged)

## Context

A review of `docs/CATALOGUE.md` found Western card games that the master
catalogue does not list and that section 6 does not exclude: whole national
traditions (Ireland, Portugal, Hungary, Czechia and Slovakia, Catalonia) and
well-known members of families the catalogue already covers (whist, rummy,
fishing, shedding).

The master catalogue in section 2 is a commitment. Every row has a wave, and
`docs/COVERAGE.md` accounts for each of the 94 rows as done, blocked or
skipped. Adding rows there would assign priorities that only a maintainer can
set, and would change the coverage totals.

## Decision

Record the missing games in a new section 7, "Candidate Additions", apart from
the master catalogue.

- A game gets a row only when a rules page for it has been opened and read. The
  row's player count and deck come from that page.
- Candidate rows carry no wave and are not counted in `docs/COVERAGE.md`.
- Each row names a likely blocker where an existing decision seems to apply.
  That is a first guess, not a finding.
- Names without a source are listed in a closing paragraph and get no row.
- Adopting a candidate means moving its row into section 2, assigning a wave,
  and adding it to `docs/COVERAGE.md`.

## Consequences

- The 94-entry catalogue, the wave plan and the coverage totals are unchanged.
- The gaps are visible in the repository instead of only in an issue tracker.
- Section 7 can go stale. When a candidate is adopted or rejected, its row
  should be moved or removed in the same change.
- Reaction games (Pig) and stake games (Tonk, Barbu) are listed with the same
  limits section 6 already sets: turn-based or points-only profiles.
