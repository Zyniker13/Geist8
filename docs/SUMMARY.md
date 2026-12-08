# Parlor Rules Lab — Summary (v0.1.0)

Parlor Rules Lab is a reference interpreter and playtester for Parlor's
card-game ruleset format, plus worked proposals for the schema extensions
that would let Parlor play the games its catalogue can't express yet.
The interpreter plays the catalogue's rulesets (and the proposed ones)
with seeded random players; the playtester finds faults in the catalogue's
rulesets and in each proposal.

## Proposal results

### 0001 — Jokers and wild cards (M4)
Unblocks decisions 0021, 0028, 0029, 0030 (Five Hundred, Hand and Foot,
Contract Rummy, Kalooki) and — partially, pending the kitty/auction half —
0042 (Bid Whist) and 0043 (Canasta).
Schema change (two new optional `deckSpec` properties): `deck.jokers`
(distinct joker cards added to the pack) and `deck.wilds` (ordinary cards
that act as wilds when melded), plus a `wildsWorth` param on melding.
Interpreter support: wild-aware melding, jokers in deck/rank/expr/strength
handling, `wildsWorth` scoring.
Rulesets (1000-game playtests, zero findings): canasta, contract-rummy,
hand-and-foot, kalooki.

### 0005 — Card-based partnerships (M5)
Unblocks decisions 0005 and 0018 (Sheepshead, Doppelkopf, Klabberjass).
Schema change: one new value for the `players.teams` string
(`"assigned"`) and three context functions (`team()`, `partner()`,
`opponents()`) that consult a per-seat team table. No other schema delta.
Interpreter support: assigned-mode team resolution in `_team_of_seat` and
team/partner/opponents functions.
Rulesets (1000-game playtests, zero findings): doppelkopf, klabberjass.

### 0004 — Declarer choices after the bid (M6)
Unblocks decision 0004 (Bavarian Schafkopf).
Schema change: two new optional params on an `auction.rounds` round —
`rotateTo` (the round rotates to a different seat/dealer) and `skipWhen`
(a round is skipped unless the condition holds), plus per-call `after`.
Interpreter support: round-level rotation/skip, before-effects, deal-var
reset, eval-context refresh.
Rulesets (1000-game playtests, zero findings): schafkopf, napoleon (0020,
same blocker class via the fixed-ladder idiom).

### 0011 — Forced overtake and closing the stock (M7)
Unblocks decision 0011 (Tute) and decision 0016 (Schnapsen, Sixty-Six).
Schema change: `follow.mode` (`overtake` / `beatLed`) and `closeStock` /
`activate` actions; no base-schema delta.
Interpreter support: dynamic forced-overtake legality, closeStock and
activate actions, draw-after-trick-when.
Rulesets (1000-game playtests, zero findings): tute, schnapsen, sixty-six.

### 0006 — Out-of-turn auction calls (M8)
Unblocks decision 0006 (Coinche) and the out-of-turn half of 0018
(Klabberjass Kontra/Re/Schenken — in scope of the mechanic but not part of
the landed ruleset).
Schema change: one optional `anyTime` block on `auction.rounds` — calls
offered to any seat while the auction is open, gated by `allowed`, with
per-call `after` and a single-shot `anytime_spent` guard.
Interpreter support: `_anytime_moves` / `_apply_anytime_call` in
`parlorlab/auction.py`.
Rulesets (1000-game playtests, zero findings): coinche.

### 0017 — Fractional scoring (M10)
Unblocks decision 0017 (Tressette).
Schema change: none — integer thirds + floor division (`/`) in the DSL do
the arithmetic (the blocked record's "no division" claim was stale).
Rulesets (1000-game playtests, zero findings): tressette.

### 0015 — Tarot decks and two-phase play (M9)
Unblocks decisions 0015 and 0044 (Königrufen, French Tarot, Dreiertarock).
Schema change: `deck.trumps` (Trump1..TrumpN) + `deck.fool` (Fool) proposed
(`schema/proposed/0015-tarot-decks-and-two-phase-play.schema.json`) and
supported by the interpreter (deck materialises trumps/Fool; trump and Fool
cards have effective suit "trump" and natural strength Trump1..N, Fool = 0).
Two-phase trick play, Excuse penalty-shift and bouts are not shipped — the
games stay blocked pending those mechanics. No rulesets landed.

## Coverage
- 34 catalogue rulesets play end to end (docs/PLAYTEST.md).
- 13 proposed rulesets (1000-game playtests, zero findings each).
- Blocked records: tarot (0015, 0044), and — with new mechanics not in the
  current DSL — Klaverjassen/Schieber Jass/Brisca/Escoba/Mus/Piquet/Bezique/
  Écarté/Pedro-Cinch/Preferans/Ninety-Nine/Thirty-One/Chinchón/Bid Euchre
  (decision 0023). See docs/decisions/ and inputs/docs/COVERAGE.md.

## Known findings
`findings/catalogue-strength-defs-assume-ace-high.json` — eight Geist3
snapshot rulesets mis-rank the ace in trick strength (bare `rankIndex`
under an A-high game). Fixed only on the Geist8 side; `inputs/` untouched.

## 0.2.0 proposals (docs-only, awaiting maintainer review)
- **0038 — Patience profiles.** One English/Pagat standard form per patience game; 3 rulesets shipped, 7 blocked (source-unavailable profiles). See `docs/proposals/0038-patience-profiles.md` and `docs/decisions/0038-source-blocked-profiles.md`.
- **0022 — Numeric bid-idiom.** Proposed `auction.numericBid`: bidder-chosen integer trick-count plus a suit/no-trump. Not implemented. See `docs/proposals/0022-numeric-bid-idiom.md`.
- **0007 — Klaverjassen roem** (trick-pattern detection for the roem; one figure per round — `meld`/`end` extension). In scope.
- **0008 — Schieber Jass push** (two-seat/partner-restricted round: forehand proposes, partner finalizes).
- **0009 — Brisca** (mid-trick conditional actions — exchange and arrastre).
- **0010 — Escoba** (fixed-target complement-capture: play cards to reach 15).
- **0013 — Piquet** (comparative per-category declaration scoring + order-dependent repique/pique bonuses + strict reckoning order).
- **0014 — Bezique** (per-card meld-reuse ledger + forced win-if-possible + Dix exchange special-card rule).
- **0019 — Écarté** (repeated conditional proposal exchange + forced overtake + trump-king special points).
- **0022 / 0023 — Pedro/Cinch** (purge and replenish, bury, deal-time point assignment) and **0022** numeric-bid idiom for Bid Euchre.
- **0024 — Preferans** (post-declarer seat-restricted whist round, light play, three-currency running ledger + defenders' quota contract).
- **0025 — Ninety-Nine (premium round)** (two-tier out-of-turn conditional overcall/raise negotiation).
- **0026 — Ninety-Nine (adding)** (non-monotonic player-chosen running total + direction reversal + per-seat coin-economy elimination).
- **0027 — Thirty-One (Scat)** (mid-game knock with final round, immediate declare-31 with late-claim penalty, per-seat life/penny elimination).
- **0031 — Chinchón** (structural-meld predicate: a run of ≥7 cards wins).
- **0037 — Michigan / Tripoli** (multi-game session wrapper: three distinct games in sequence, combined overall result).

No 0.2.0 rulesets or rulesets-changes are implemented; the tag is held on maintainer review.
