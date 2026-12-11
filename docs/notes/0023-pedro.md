# 0023 — Pedro / Cinch: the purge built as `exchange.purge`, the bid on the ladder

## What was built

Pedro (the catalogue's Double Pedro / Cinch / High Five) ships as
`proposed-rulesets/0023/pedro.ruleset.json` on three pieces:

- **`exchange.purge`** (`parlorlab/purge.py`, decision 0023's blocker 1):
  a forced, automatic exchange phase. Every seat discards everything that
  fails a per-card `keepIf` expression; the dealer then takes ALL matching
  cards left in the talon plus fillers to `fillTo` (the dealer's hand may
  exceed six when there are many trumps); the other seats refill to
  `refillTo`. The dealer's trump-gathering runs before the other seats
  refill, so no trump is consumed by a filler draw.
- **The 7–14 bid** on the shipped `auction.ladder`: levels are the point
  totals 7..14 and the strains are the suits, so the winning bid's level
  is the contract size and its strain names trumps. The ladder's `result`
  gained `level`/`strain` store addresses (decision 0059) so a ruleset can
  keep the two parts separate without parsing the contract string.
- **The pedro defs**: the trump five (`isPedro`) and the other five of
  trumps' colour (`isLowPedro`, the bower pattern) both count as trumps
  ranking between the six and the four; the strength def is a flat
  ace-high ternary chain (the DSL's `rankIndex` is ace-low and ignores the
  ruleset's order).

## Scoring

Scoring cards: the trump ace, jack, ten and two (1 each) and the two
pedros (5 each) — 14 points a deal. The opponents always add the points
they win; the bidding team adds what it wins if it made the bid, else
subtracts the bid. First team to 62 wins.

The trump two's point goes to the team of the player it was **dealt** to,
not the trick winner (decision 0023's blocker 3). This turned out to be
expressible without a new scoring model: the purge phase's `before` effect
snapshots `deal.twoHolder[s]` from the dealt hands (or the talon, which
the dealer will take — the two of trumps is always a trump the dealer
collects), and the score effect adds the point to that seat's team. The
two is excluded from `cardPoints` so the trick-winner path never scores it.

## Simplifications

- The "bury" play (a player starting with more than six cards — all
  trumps — plays a face-up stack where only the top card counts and
  burying a scoring trump is illegal; decision 0023's blocker 2) is NOT
  modelled: after the purge, hands are six cards or fewer except in the
  rare dealer-takes-everything-talon case, and the reference interpreter
  plays the stack as ordinary play. The ruleset's `tricks` is
  `untilHandsEmpty`, which absorbs the variable hand sizes. Recorded as a
  simplification, not a blocker.
- The "bidder goes out" end-game situation (both teams at 55+) is not
  modelled; the target check plays on.
- The dealer-forced 7-bid when the first three pass: the ladder's
  `allPass: end` closes the auction with no contract; the purge's
  `keepIf` then keeps nothing (deal.trump is null) and the deal cycles
  with no points. A forced-bid rule would need an all-pass action the
  ladder does not have; recorded, not built.

## Verification

- `tests/test_purge.py`: 4 tests (forced single move, refill to six, the
  dealer takes every remaining trump, conservation + discard contents).
- `tests/test_ladder_result.py`: 2 tests (level/strain storage, and the
  no-level/strain path leaving the vars untouched).
- `scripts/check_proposed.py`: OK.
- 1,000-game playtest: `pedro.proposed: 31/1000 finished (documented
  exception), clean` — Pedro joins the naive-bidding exception class
  (oh-hell, contract-bridge): the random bidder always takes the maximum
  bid (14), rarely makes it, and the set penalty drives both team scores
  negative, so the cumulative 62 target is unreachable under uniform
  random play. docs/SUPPORT.md records the entry; the mechanics were
  verified rule-exact separately (see below).

## Scoring verification (independent of the playtest's clean verdict)

A clean playtest proves no error/loop/wedge, not correct scoring, so the
score effect was verified against the rule on single deals:

- The trump two's point is attributed by a purge-phase `before` effect
  snapshot (`deal.twoHolder[s]`); the snapshot matched the actual holder
  of 2-of-trumps on every seed checked (1, 2, 3).
- Seed 1's per-deal delta decodes exactly: defense team 0 wins its 6
  trick points; the bidding team (seat 1, team 1) is set on its 14-bid
  (−14) and holds the trump two (+1) = −13. Actual {0: 6, 1: −13}. ✓
- `cardPoints` verified per card: trump A/J/10 = 1, pedro/low-pedro = 5,
  non-scoring trump = 0, non-trump = 0.