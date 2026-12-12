# 0001 — Checker reference policies

Date: 2026-11-30

## Context

M0's checker must pass on the four example rulesets, but the examples use a few
constructions that a naive strict reading of the schema would reject:

- Expressions address variables by a prefix that does not always match the
  variable's declared scope: `match.score` names a `seatMatch` variable in
  cribbage and hearts, `match.above`/`match.games` name `teamMatch` variables
  in bridge.
- Hearts references `deal.index` in expressions but never declares it.
- Bridge's auction phase sets `"declarer": { "set": "deal.declarer", "rule":
  "firstOfWinningSideToNameStrain", "ruleId": "BRG-2.5" }`, where `rule` holds
  a strategy name, not a rule id.
- No example sets a phase `next` field; phase order is the array order.

## Decision

The checker enforces references, not strict scope identity:

1. **Variable prefixes.** A variable is addressable through any prefix of its
   scope: `match.x` may name a `match`, `teamMatch` or `seatMatch` variable;
   `deal.x` may name a `deal`, `teamDeal` or `seatDeal` variable; `team.x` and
   `seat.x` name the corresponding pair. The prefix must be one of the
   variable's scope family, and the name must be declared.
2. **Built-in context variables.** `deal.index` (the deal number) is built in
   and needs no declaration. Recorded in `BUILTIN_VARS` in
   `scripts/consistency.py`; extend that table as the engine grows.
3. **Rule references.** A string in a `rule`-like field is checked against
   `rules[]` only when the field is a plain rule reference
   (`rule`, `firstLeaderRule`, `doubleRule`, `winnerRule`, `pointsRule`).
   Object-valued params (like bridge's `declarer`) carry a `ruleId` for the
   rule and a `rule` for the strategy; the checker validates `ruleId` against
   `rules[]` and does not treat the strategy name as a rule reference.
4. **Phase reachability.** The default flow is list order; a `next` field
   overrides it. A phase is reachable if it is the first phase or is the
   `next` of a reachable phase or immediately follows one in list order.
5. **Deck sizes.** Only the built-in base decks (`french-52`, `euchre-24`)
   have known sizes; a deal is an error when the cards it deals for the
   largest player count exceed the deck size. Unknown base decks are skipped,
   not failed.
6. **Card ids.** Quoted card ids in expressions must exist in the deck after
   `remove`/`add`. The deck's own `add`/`remove` lists are validated for
   shape only.

## Consequences

- The checker is a consistency net, not a full type-checker of the expression
  language; the engine remains the authority on what an expression means.
- New built-in context variables or base decks must be added to
  `scripts/consistency.py` when the engine gains them.
- If a future ruleset needs a construction the checker cannot express, the
  fix is to extend the checker's policy (and its tests), never to loosen a
  check silently.
