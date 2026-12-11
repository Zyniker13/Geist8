# 0060 — Preferans: an honest attempt, and the exact rules that stay unexpressible

## Context

Preferans / Russian Preference (catalogue 0024) is the next M16 item. The
ROADMAP's 2026-12-08 correction says a blocked record needs a real attempt
(code and tests showing exactly which rule fails), and the standing goal
says to build rather than defer. This record is that attempt's result:
which blockers the shipped DSL already covers, and the two that need a
genuinely new cross-cutting primitive.

## What the shipped DSL already covers

- **The 6–10 trick-plus-suit bid**: `auction.numericBid` (decision 0045)
  is exactly a bidder-chosen integer trick-count plus a suit with strict
  count increase — Bid Euchre's shipped idiom. Preferans's ranking (count
  first, then suit) needs a tie-break the numeric bid does not model, but
  the bid shape itself is expressible.
- **The talon** (declarer shows the two cards, adds them, discards two
  face down): the Skat pattern — `exchange.kitty`/`exchange.discardTo`
  with a declarer-only `seats` filter (Dreiertarock's shipped filter).
- **The trick play**: `follow.mustFollow` + `winner:
  highestTrumpElseLedSuit`, the Skat/Pitch pattern.
- **The Piquet 32 deck and the 10-card deal**: shipped (`deck.remove` +
  deal packets).
- **The defenders' quota (4/2/1 tricks)**: this is NOT a second contract
  engine contract — it is a trick-count threshold read from the declarer's
  bid in the score phase (`deal.tricksWon` folds), the same shape as
  Chinchón's go-out condition read at scoring time. Expressible.
- **A seat-restricted decision round** (the whist round): the whist choice
  is a per-seat call offered to the two defenders with a joint outcome.
  The shipped `anyTime` calls (proposal 0006) offer a call to every seat
  whose `allowed` holds, with `sets` and a single-shot `anytime_spent`
  guard — the two defenders' whist/pass choices are expressible as two
  `anyTime` calls gated by `allowed: seat != declarer`, with the joint
  outcome read from the two flags in the play phase's `when`/`activeSeats`.

## What stays blocked after the attempt

Two rules need primitives the DSL does not have, and no smaller idiom
expresses them:

1. **Play in the light is a TWO-seat combined-hand play.** The shipped
   `dummy` spec (`parlorlab/trick.py`) controls ONE exposed seat from ONE
   controller. The whister plays from BOTH defenders' hands at once — the
   turn cycle must offer the whister's controller the union of two hands,
   and the trick's follow-suit obligation must be evaluated against each
   hand's cards. Generalizing `dummy` to a list of controlled seats is a
   cross-cutting trick-play change (turn order, `_next_to_play`, follow
   gating, and the trick-winner attribution all assume one seat per turn
   slot); it is not a param tweak. **This is the decisive blocker.**
2. **The three-tier scoring ledger is a multi-currency running ledger.**
   Whist points (×1, per-defender-trick payments from declarer to the
   whister(s), THROUGH the hand), pool points (×10), and dump points (×10,
   distributed among whisters) are three running currencies with
   per-trick inter-player payments and a second make/fail (the quota) on
   top. The shipped `score` mechanic computes one final score per seat at
   the end; `onTrickEnd` can add to a deal var but cannot express a
   per-trick payment from one seat's ledger to another's mid-hand with the
   whist/quota distribution. The per-trick whist payment is the part with
   no idiom; the pool/dump make-fail could be a final score, but the whist
   ledger cannot.

## Decision

Preferans stays blocked, on the two rules above, recorded with this real
attempt. The whist round, the quota, the bid, the talon, and the trick play
are all expressible and were not built because the light-play and the
whist ledger are load-bearing: without play-in-the-light the whist round
has no effect (a whister's defining right is to play both hands), and
without the whist ledger the whist points — the payment the whist round
exists to trigger — have nowhere to go.

## Consequences

- No Preferans ruleset ships this milestone. The next M16 items (Ninety-Nine
  premium/adding, Thirty-One, Michigan) are attempted in order.
- The two missing primitives are named precisely: a multi-seat `dummy`
  (controller plays a LIST of exposed seats) and a per-trick inter-seat
  payment in the scoring model. Either would unblock Preferans together
  with the shipped whist-round and quota idioms above.