# 0066 — Preferans' whist round IS expressible with the shipped auction (corrects decision 0024 blocker 1)

## Context

Preferans (catalogue 0024) was recorded as blocked on four features, the
first being the whist decision round: a post-declarer, seat-restricted
decision round the DSL's auction mechanics "don't evidence" — decision 0024
claimed there is no way to run a second decision round restricted to the two
non-declarer seats after the declarer is fixed. M20's standing goal requires
a real attempt before a game stays blocked, and the ROADMAP says to build
rather than defer.

## Finding

The whist round **is expressible** with the shipped `auction.rounds`
machinery — no new primitive is needed. A second round with:

- `rotateTo: "left(dealer, 1)"` (or any defender) opens the round at a
  defender;
- `skipWhen: "seat == deal.declarer"` excuses the declarer from the round
  (the shipped `skipWhen`, the Schafkopf declarer-only-round pattern,
  decision 0004 — it surfaces an implicit skip move so the phase cannot
  dead-end);
- `endWhen` closes the round once both defenders have called (e.g. a
  `deal.whistDone` var set by the second defender's call, or the round's
  `allPass`/`called >= num_seats` accounting).

A probe (a two-round auction: round 1 bids and sets `deal.declarer`, round 2
is the whist round) confirmed the move generation: in round 2 the declarer is
skipped and the defenders are offered `whist`/`noWhist`. The declarer is
written by round 1's bid `sets` (`{"set": "deal.declarer", "to": "seat"}`),
the same idiom Bid Euchre and Schafkopf use.

The probe's first failure was an artifact, not an engine bug: a ruleset whose
ONLY phase after the deal is the auction closes the auction via `endWhen`,
which ends the deal cycle and **redeals** (resetting the declarer) because
there is no trick-play/score phase to advance into. With a phase after the
auction (as every real ruleset has), the declarer persists and round 2 opens
correctly.

## Decision

- Decision 0024's blocker 1 (the whist round) is **surmounted** with the
  shipped auction: a seat-restricted second round via `rotateTo` +
  `skipWhen` + `endWhen`. Corrected here.
- The remaining Preferans blockers after this: play-in-the-light (built in
  M20 as the dummy `seats` list, decision 0064's sibling — `parlorlab/trick.py`
  `_dummy_spec` `seats`), the three-tier whist/pool/dump ledger with
  per-trick inter-seat payments, and the defenders' quota. The ledger and
  quota are score-phase expressions over per-seat trick counts and the
  whist flags — expressible with the `score` mechanic's `let`/`if`/`add`
  effects and the per-trick `onTrickEnd` adds (the declarer pays the whister
  the contract value per defender trick is an `onTrickEnd` effect keyed on
  the trick winner).

## Consequences

- Preferans' whist round needs no new auction primitive; it is a ruleset-side
  second round.
- The remaining Preferans work (ledger, quota, ruleset, playtest) is
  score-phase and ruleset composition, not a new engine mechanic.
- Probe removed (it was a scratch verification, not a committed test); the
  finding is recorded here so the whist round is not re-litigated as blocked.