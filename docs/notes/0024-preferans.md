# 0024 — Preferans: the whist round, play-in-the-light, and the ledger built (M20)

## What was built

Preferans (the catalogue's Russian preference game, decision 0024) ships as
`proposed-rulesets/0024/preferans.ruleset.json` on three pieces, two of them
new primitives from this milestone and one proven expressible:

- **Play-in-the-light** (`parlorlab/trick.py`, the dummy `seats` list, M20):
  a single whister plays BOTH defenders' face-up hands. The `dummy` spec's
  `seats` list lets one `controlledBy` controller play several exposed hands;
  each controlled seat's turn routes to the controller with the card leaving
  that seat's hand. A null controller (no whister named) makes the dummy
  inert.
- **The whist round** (decision 0066 proves it needs NO new primitive): a
  second `auction.rounds` round with `rotateTo` (open at a defender),
  `skipWhen: "seat == deal.declarer"` (excuse the declarer), and the round
  closing via `called >= num_seats`. The defenders choose whist/noWhist; the
  declarer is skipped. This corrects decision 0024's blocker 1.
- **The three-tier ledger** (whist/pool/dump): score-phase expressions over
  the per-seat trick counts (`deal.tricksWon`), the defenders' trick count
  (`deal.defTricks`, accumulated in `onTrickEnd`), the whist flags
  (`deal.whisted[seat]`), and the quota (`deal.contractBid == 6 ? 4 : == 7 ? 2 : 1`).
  The declarer's pool points (make/fail), the whisters' whist points (per
  defender trick), and the dump penalty (quota failure) are `let`/`if`/`add`
  effects.

## The build

- **Deck:** the Piquet 32 (french-52 minus the 2–6), aces high, tens natural.
- **Bid:** a 6–10 trick-plus-suit `numericBid` (the highest bidder is the
  soloist); the bid round runs to `called >= num_seats` so the declarer is
  set before the whist round opens.
- **Talon:** `exchange.kitty` — the declarer takes the two talon cards and
  discards (the Skat pattern).
- **Play:** `trick-play`, no-trump-or-named-trump, follow suit, highest trump
  else highest of the led suit; the `dummy.seats` gives a whister both
  defenders' hands when one whists.
- **Score:** the three-tier ledger above.

## Simplifications

- The misère bid and the all-pass (raspasovka) game are variants deferred to
  M6 (decision 0002), not built.
- The Leningrad/Rostov regional variants are not modelled.
- Under uniform random play the random bidder overbids and the set penalty
  drives all scores negative, so the match rarely reaches the target — the
  naive-bidding pathology (the same class as Pedro/oh-hell/bridge). The
  mechanics are rule-exact; the finish rate is a policy limit, recorded for
  M22's heuristic bidder.

## Verification

- `tests/test_dummy_seats.py`: 3 tests — a controlled seat's turn is played
  by its controller, the controller plays from the controlled seat's hand,
  and the single-seat dummy is unchanged.
- `scripts/check_proposed.py`: OK.
- End-to-end probe: whists fire (226+ per 8000-move run), the light play and
  ledger run, games complete deals.
- 1,000-game playtest: see STATUS.md.