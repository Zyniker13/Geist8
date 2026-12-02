# 0004 — Bavarian Schafkopf is blocked: no declarer post-bid card/suit choice mechanic

- **Date:** 2026-12-01
- **Status:** accepted (blocker recorded; game moved to Needs the Maintainer)

## Context

Bavarian Schafkopf (Wave 3) has six contracts: Rufer, Wenz, Solo, Wenz Tout, Solo Tout, and Sie. Two of them require a choice the declarer makes *after* the auction, and the current mechanic set has no way to capture it:

1. **Rufer (Sauspiel):** the declarer calls a non-trump ace; the holder of that ace is the declarer's hidden partner. The partner is the seat that holds the called card. The DSL has a `holderOf(card)` function (used by Skat, Belote, Hearts), so the partner *is resolvable* — but only if the called ace is captured as a deal variable. No mechanic sets it: `auction.ladder` sets only `deal.contract` and `deal.declarer`, and there is no declarer "name a card" call.
2. **Solo / Solo Tout:** the declarer names any suit as trumps below the lords. The named suit must be captured as `deal.trump`. `auction.rounds` can capture a *suit* choice (Euchre's `nameTrump` round uses a `name` call with `param: suit`), but it is tied to Euchre's order-up flow and there is no declarer "name a trump suit" round in the Schafkopf auction.

A first draft of the ruleset declared `deal.partner` and `deal.calledAce` and used them in scoring, but no phase set them, and `trumpSuit()` returned `deal.contract` (= `'solo'`) for a Solo instead of a named suit. That draft was internally inconsistent (the Rufer and Solo/Solo Tout contracts would fault at runtime) and was not committed.

## Decision

Record Bavarian Schafkopf as **blocked** under Needs the Maintainer, in the same class as Bid Whist, Canasta and French Tarot: a mechanic the schema/engine does not provide. Remove the uncommitted draft. Do not commit a partial ruleset that is broken for three of its six contracts.

## Consequences

- The Bavarian Schafkopf catalogue entry stays open until a declarer post-bid choice mechanic exists (a declarer "call a card" that sets a deal variable resolvable by `holderOf`, and/or a declarer "name a trump suit" round).
- The `holderOf(card)` DSL function already exists, so the Rufer's partner is one mechanic away once a card-choice call is available.
- Wenz, Wenz Tout and Sie are expressible with the current mechanics, but they are not the game the catalogue names (the catalogue entry is defined by the Rufer's hidden called-ace partner), so a partial is not "done."
