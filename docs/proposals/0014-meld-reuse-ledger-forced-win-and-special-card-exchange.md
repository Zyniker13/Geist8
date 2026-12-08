# 0014 — Per-card meld-reuse ledger, forced win-if-possible, and special-card exchange (Bezique)

**Status:** proposal for M16. Targets the blocker recorded in
`inputs/docs/decisions/0014-bezique-blocked-meld-reuse.md`
(Bezique blocked: the per-card meld-reuse constraint, the Close's
forced win-if-possible, and the Dix exchange are not expressible).

## Problem

Bezique's defining features are three independent blockers:

1. **The meld-reuse constraint.** A card may score a second time only when
   it is placed into a *different kind* of meld (e.g. a Queen of trump in
   a trump marriage and later in a trump sequence — but not in another
   marriage). This is a stateful, cross-turn, per-card, per-meld-kind
   constraint: a ledger of, for each card, the set of meld kinds it has
   already scored in.
2. **The Close's forced win-if-possible.** For the last six tricks the
   player must follow the suit led if possible and win the trick if
   possible (and trump if unable to follow). This is a dynamic,
   trick-state-dependent obligation — no static predicate can express it.
3. **The Dix exchange.** The seven of trump may be exchanged for the
   turn-up trump after winning a trick (scoring 10), or scores 10 when
   played to a trick. This is a special-card exchange mechanic.

## The idiom

Three new mechanics:

- **`meld.reuse_ledger`** — a per-card, per-meld-kind ledger that tracks
  which kind of meld each card has scored in, and allows (or forbids) a
  second score depending on whether the kind differs.
- **`trick.mustWin`** — a dynamic trick-play predicate that changes per
  trick and forces the player to win or trump when able, evaluated against
  the current trick state.
- **`exchange.specialCard`** — a special-card exchange (e.g. the seven of
  trump for the turn-up trump) triggered after winning a trick.

## What is and is not unblocked

- **Unblocked:** Bezique via all three features. Its expressible core
  (Bezique 64 deck, 8-card deal, turn-up trump, no-follow-suit trick play,
  stock draw, named melds, brisques, 1000-point game) already works.
- **Not unblocked:** other games whose defining features are
  meld-reuse/forced-win/special-card exchange — blocked by the same idioms.

## Alternatives considered

- **Reuse `meld.declare`.** Rejected: it computes the declarer's own meld
  sum for the current declaration, not a cross-turn per-card ledger.
- **Static `playAllowed`.** Rejected: cannot depend on the current trick
  contents (the Close) or force a player to win.
- **A single `exchange.kitty`.** Rejected: the Dix is a special-card swap,
  not a stock exchange.

## Consequences

- Needs a schema delta and engine changes in the meld, trick-play and
  exchange paths. No rulesets land until it is accepted.
- Distinct from the other M16 proposals; no cascading dependency.
- Do not tag v0.2.0 over this proposal — it is for maintainer review.
