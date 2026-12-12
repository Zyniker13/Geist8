# 0002 — Key variants as options vs. separate files

Date: 2026-12-01

## Context

M2 requires "every Wave 2 game **and the key variants the catalogue names**."
Several Wave 2 games name variants in their catalogue row:

- Spider — one-, two-, and four-suit modes.
- Whist — short/long scoring.
- Oh Hell — dealer hook optional.
- Rummy — optional layoff.
- Golf — four-, eight-, and nine-card variants later.
- President — rank transfer options.
- Durak — transfer variant separate overlay.
- Pitch — 5-, 7-, and 10-point options later.

These fall into two shapes: a variant that is a **parameter choice** (a number or
a boolean the base rules already express) and a variant that **changes the
structure** of the deal, the phases, or the scoring (a new phase, a new zone, a
different ledger).

## Decision

- A key variant that is a parameter choice is expressed as an **option** in the
  base ruleset, with the option's `rules` pointing at the rule it governs.
  Spider's suit count is the `suits` option; Oh Hell's point handling is the
  `exactPoints`/`wrongPoints` options; Golf's deal count is the `deals` option.
- A key variant that changes structure is **not** folded into the base ruleset.
  It is named in the base ruleset's note under "Not modelled (deferred)" and is
  built as a **separate variant file** in M6, the way the Contract Bridge
  Chicago example is a variant of the base bridge ruleset.

## Consequences

- The base ruleset stays the honest standard version; a variant is a file, not
  a flag, when it changes how the game plays.
- M6's variant files are the home for Whist short/long, Rummy layoff, Golf
  four/eight/nine-card, President rank transfer, Durak transfer, and Pitch
  5/7/10-point.
- A variant that needs a construction the schema cannot express (jokers, wild
  cards, a kitty) is recorded under Needs the Maintainer, not forced into a
  variant file.
