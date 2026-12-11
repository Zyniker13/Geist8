# 0058 — Écarté's proposal exchange is expressible: `exchange.proposal` (proposal 0019)

## Context

The catalogue decision (`inputs/docs/decisions/0019-ecarte-blocked-proposal-exchange.md`)
recorded Écarté as blocked on three mechanics: the repeated, out-of-turn,
conditional proposal exchange, the forced overtake (Stichzwang), and the
order-dependent special points (the trump-king declaration and the
no-exchange vulnerability points). The ROADMAP's 2026-12-08 correction says
to build rather than defer, and decision 0052 had already shown the forced
overtake maps to the shipped `follow.mode: "overtake"`.

## Finding

The proposal exchange is a **two-seat state machine**, not a loop construct:

1. The proposer (the elder hand) has the first word: propose or play.
2. A proposal gives the responder (the dealer) buy or reject.
3. A buy hands the word back to the proposer, who lays down a chosen count
   of cards and draws the same count from the talon.
4. The loop repeats (the proposer may propose again) until the proposer
   plays or the responder rejects; with the talon empty the proposer's only
   word is play.

That is expressible as one new mechanic, `exchange.proposal`
(`parlorlab/proposal.py`), with no loop primitive: moves are calls
(`propose`/`buy`/`reject`/`play`/`exchange`), the turn lives in
`mech["proposal"]`, and the phase's done-check is `proposal_done`. The
trump-king declaration is a single-shot `declare` call with an `allowed`
gate and `set`/`to` run with `seat` bound — the same shape as the auction's
`anyTime` calls.

The order-dependent special points need **no event-ordering primitive**:
the mechanic exposes three mech counters to the DSL (`exchanges()`,
`proposals()`, `rejections()`), and the vulnerability rule is a plain
expression over them (elder hand vulnerable when `proposals() == 0`;
dealer vulnerable when `rejections() > 0`; three or more tricks concedes a
point). The counters record what happened during the exchange phase, which
is exactly the ordering the score phase needs.

## Decision

Build `exchange.proposal` as a general mechanic (params: `proposer`,
`talon`, `discardTo`, `maxBuy`, optional `declare`), ship
`proposed-rulesets/0019/ecarte.ruleset.json` on it, and record proposal
0019 as implemented. The catalogue decision's blocker 1 (the proposal
exchange) and blocker 3 (the special points) are surmounted; blocker 2
(Stichzwang) was already surmounted by `follow.mode: "overtake"` (0052).

## Consequences

- Écarté plays end-to-end: deal, proposal loop with buys/rejects, the
  trump-king declaration, five tricks with the forced overtake, trick
  points, declaration point, and the vulnerability points.
- The mechanics are seat-agnostic: any two-seat game with a propose/buy/
  reject negotiation (and any multi-seat game that names one proposer) can
  use `exchange.proposal` by naming its proposer.
- Tests: `tests/test_proposal_exchange.py` (4 tests). Playtest: see
  STATUS.md.