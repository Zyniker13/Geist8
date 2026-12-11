# 0057 — Bezique: the trick-winner meld declaration, the per-card reuse ledger, and `cardId`

## Context

Bezique (catalogue 0014) was recorded as blocked by three features
(`inputs/docs/decisions/0014-bezique-blocked-meld-reuse.md`): the per-card
meld-reuse constraint (a card scores a second time only in a *different kind* of
meld), the Close's forced win-if-possible, and the Dix exchange. Decision 0052
found the Close maps to the shipped `follow.mode: overtake`. The remaining gaps
were the trick-winner-gated meld declaration with its reuse ledger, and the
trump-dependent melds (the DSL has no string concatenation to name the trump
marriage's cards from `deal.trump`).

The ROADMAP's 2026-12-08 decision approves building the mechanics, not only
proposals.

## Decision

- **`meldDeclare` on `trick-play`** (`parlorlab/trick.py`): after winning a
  trick, before the Close, the winner may declare one meld from hand. A ruleset
  names its meld kinds in `meldDeclare.kinds`: each kind maps to
  `{cards: [...], points: N}` (a fixed list) or `{cardsExpr: <expr>, points: N}`
  (a DSL expression evaluating to the card ids — the trump-dependent Bezique
  melds name their cards from `deal.trump`). A legal meld is a kind whose cards
  the seat holds and none of whose cards has already scored in that kind.
- **The per-card reuse ledger** lives in `mech["meld_ledger"]`: a mapping card
  id -> the kinds it has scored in. A card may score a second time only in a
  different kind, so a meld is legal only when none of its cards has already
  scored in that kind. The ledger is updated when a meld is declared.
- **`cardId(rank, suit)`** (`parlorlab/context.py`): build a card id from a rank
  and a suit. The DSL has no string concatenation, so the trump-dependent melds
  (the trump marriage) name their cards with `cardId('K', deal.trump)`.

The Dix exchange and the Close's forced win-if-possible are recorded as the
remaining Bezique gaps (the Close maps to `follow.mode: overtake`; the Dix
exchange needs a special-card swap the DSL does not yet have) — the ruleset
ships the meld declaration, the reuse ledger, the no-follow-suit play, the stock
draw, and the brisques, with the Dix exchange noted as a follow-up.

## Consequences

- Bezique ships (`proposed-rulesets/0014/bezique.ruleset.json`): the 64-card
  Bezique deck, the 8-card deal with a turn-up trump, the trick-winner meld
  declaration with the reuse ledger, the no-follow-suit trick play, the stock
  draw, and the brisques. It plays a full game without error.
- `meldDeclare` and `cardId` are general: any marriage/meld game with
  trick-winner declarations and a reuse ledger can use them.
- check.sh green (241 tests, 33 proposed rulesets OK).