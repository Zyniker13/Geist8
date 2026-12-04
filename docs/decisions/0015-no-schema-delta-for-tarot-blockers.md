# 0015 — No proposed schema delta for tarot-deck blockers

- **Date:** 2026-12-04
- **Status:** accepted

## Context

M9 assigns the tarot-deck and two-phase-play mechanics to French Tarot,
Königrufen and Dreiertarock (decisions 0015 and 0044). Both records
state that the blocker is a special trump deck (22 numbered trumps + the
Sküs/Fool, per-card point values, the Fool-never-taken rule) plus
two-phase play, contracts with a penalty shift, and bouts with complex
scoring.

The base JSON Schema (`inputs/schema/ruleset.schema.json`) constrains the
trick model to one card per player per trick and a single collection per
trick; `deckSpec` is rank+suit ids only. There is no schema-expressible
path to a 22-card trump suit, a Fool card, or a second phase in a trick —
adding one would be a new engine class, not a schema extension.

## Decision

Ship M9 as a proposal + decision record, with no `schema/proposed/0015-…`
file and no rulesets. Both catalogue records remain blocked (need the
maintainer) under `Needs the Maintainer`.

## Consequences

- No proposed rulesets: French Tarot / Königrufen / Dreiertarock stay in
  the catalogue's blocked records, not in `proposed-rulesets/`.
- The existing checker run is unchanged; no code is shipped.
- If a tarot deck is ever added, proposal 0015's document lists the
  smallest shape (`deck.trumps` + `deck.fool` + a second trick phase),
  which the schema can later express.
