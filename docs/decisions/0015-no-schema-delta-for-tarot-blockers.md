# 0015 — Tarot deck extension (no two-phase play yet)

- **Date:** 2026-12-04 (extended 2026-12-06)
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

Ship M9 as interpreter support for the trump-deck blocker (proposal
0015): a proposed schema with `deck.trumps` / `deck.fool`, trump and Fool
card ids in the state/deck, effective suit "trump" and natural strength in
the trick path. Two-phase trick play, the Excuse penalty-shift and bouts are
not shipped — both catalogue records remain blocked (need the maintainer)
under `Needs the Maintainer`; no rulesets landed.

## Consequences

- No proposed rulesets: French Tarot / Königrufen / Dreiertarock stay in
  the catalogue's blocked records, not in `proposed-rulesets/`.
- The deck-size check counts trumps and Fool.
- Interpreter support for the trump deck is shipped; two-phase trick play,
  the Excuse penalty-shift and bouts remain blocked.
- If a two-phase play is added, proposal 0015's document lists the
  smallest shape (`trick.phase2`), which the schema can later express.
