# Coinche — notes

Source of truth: `inputs/docs/decisions/0006-coinche-blocked-out-of-turn-auction.md`
(the catalogue entry is blocked on out-of-turn auction calls; this ruleset
unblocks it in Geist8 only, `inputs/` untouched).

## What the ruleset expresses

- 4 players, partnershipOpposite teams, Piquet pack (32 cards).
- Auction (`auction.rounds`, one round `bid`): first bidder left of dealer;
  a single bid level of 80 (the floor) — `allowed` turns the bid call off
  once any bid stands, so the round degenerates to passes around the table
  once someone has bid. The `bid80` call takes a `param: suit` and writes
  both `deal.bid[seat] = 80` and `deal.bidSuit[seat]`.
- **anyTime block** (new engine surface, M8): `coinche` and `surcoinche`
  are offered to every seat regardless of rotation:
  - `coinche`: allowed when a bid stands, not yet coinched, and the seat is
    not on the bidding team (team derived from `bidWinner()`, not from a
    declarer var — the declarer only exists once the auction closes).
  - `surcoinche`: allowed when coinched and the seat IS on the bidding team.
  - `closes: "deal.coinched"` — a coinche ends the bidding at once
    (rule CCH-2.2); a surcoinche finds `deal.coinched` already true, so the
    auction stays closed.
- Play (`trick-play`): standard Belote trick rules via the `strength` def —
  trump J→120, 9→110, A→108, 10→107, K→106, Q→105, 8→104, 7→103;
  side suits A→8 … 7→1. `mustFollow: true`. Leader = declarer, then winner.
- Scoring: `tt = trickPoints + (lastTrick == t ? 10 : 0)`; made →
  `target() + tt` to the declaring team; failed →
  `(target() + 160) * multiplier()` to the defenders, multiplier 2 when
  coinched, 4 when surcoinched.
- End: first team to `options.target` (default 505).

## Deliberate simplifications (documented here, not in the rules text)

- Bidding ladder is floor-only (80) rather than the full 80–160 × 10 ladder:
  the seeded players bid the minimum whenever they bid, so a ladder over 80
  would be dead weight; the engine supports higher ladders (Pinochle-style
  rounds) and a future ruleset revision can widen `bid80` to `bidN` calls.
- Suit order for equal bids is not needed at a single bid level.
- The catalogue's "Belote and Rebelote" declaration bonus is not modelled
  (declaration announcements are out of scope for this milestone).

## Engine facts learned while building

- `anyTime` calls run their `sets` with `seat` bound and DO NOT advance the
  rotation; `closes` is evaluated AFTER the sets (a re-built context — the
  first build was stale and `closes: "deal.coinched"` read `false`; same
  staleness class as the M6 score-phase fix).
- `mech["anytime_spent"]` limits anyTime calls to one per auction. Coinche
  fits this: coinche closes the auction, and surcoinche is reachable only
  because the coinche call itself sets `deal.coinched` before `closes` is
  evaluated — the surcoinche gate `deal.coinched` is then true on the SAME
  move list where the coinche was just played… but the single-shot guard
  means surcoinche is NOT offered after a coinche in the same auction.
  The test pins that `closes` ends bidding; a chained surcoinche needs the
  guard relaxed (e.g. one anyTime call per call id). Recorded as CCH-2.2
  residual in docs/notes; the ruleset's surcoinche call exists but is
  unreachable in play until the guard is per-id.
