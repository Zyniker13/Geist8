# 0052 — Bezique and Écarté: the forced-win/overtrump parts map to shipped follow.mode; the named features stay blocked

## Context

The ROADMAP's 2026-12-08 correction says to check shipped mechanics
(`follow.mode` overtake/beatLed and `closeStock`) before writing new schema for
the M16 blockers. Bezique (0014) and Écarté (0019) each have a trick-play
obligation that sounds like a new mechanic; this record checks whether the
shipped `follow.mode` already covers them.

## Finding

- **Bezique's Close** (the last six tricks: follow suit if possible and win the
  trick if possible, trump if unable to follow) is the **forced win-if-possible**
  obligation. `follow.mode: "overtake"` (Tute, decision 0011) is exactly this —
  a player who can beat the best card so far must play one — and `follow.when`
  switches it on mid-deal. So the Close's play rule is expressible with the
  shipped `follow.mode`.
- **Écarté's forced overtake** (Stichzwang: a player who cannot beat the highest
  card of the suit led must play a lower card of that suit, or trump, or discard)
  is the same `follow.mode: "overtake"` obligation.

So neither game's trick-play obligation needs new schema. What keeps each blocked
is its **catalogue-named feature**, which is a different mechanic class:

- **Bezique**: the per-card meld-reuse constraint (a card scores a second time
  only in a *different kind* of meld — a cross-turn, per-card, per-meld-kind
  ledger) and the Dix exchange (swap the seven of trump for the turn-up trump).
  The `meld.declare` mechanic computes a single total with no per-card reuse
  ledger, and no exchange mechanic swaps a specific held card for the turn-up.
- **Écarté**: the proposal exchange (a repeated, out-of-turn, conditional
  buy/reject negotiation that ends on a player's choice) and the order-dependent
  special points (the trump-king declaration point, the no-exchange points).
  The exchange mechanics are discrete single-shot phases with no loop, no
  buy/reject primitive, and no out-of-turn concept; the score mechanic is a final
  score with no event ordering.

## Decision

- The forced-win / forced-overtrump obligations of Bezique's Close and Écarté's
  Stichzwang are recorded as expressible with the shipped `follow.mode: overtake`
  (no new schema needed).
- Bezique and Écarté stay blocked on their catalogue-named features (the
  per-card meld-reuse ledger and the Dix exchange for Bezique; the proposal
  exchange loop and the order-dependent points for Écarté). Do not commit a
  partial that drops those features.

## Consequences

- A future Bezique build needs a per-card, per-meld-kind reuse ledger and a
  special-card exchange; the Close's play rule is already covered by
  `follow.mode`.
- A future Écarté build needs a repeated out-of-turn proposal/buy/reject exchange
  loop and an order-dependent scoring primitive; the Stichzwang is already
  covered by `follow.mode`.