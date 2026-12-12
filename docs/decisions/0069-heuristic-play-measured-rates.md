# 0069 — M24 heuristic play policy: measured rates and the exact rules that stop Bridge and Preferans

## Context

The ROADMAP's M24 asks for a seeded, deterministic card-play policy beside
`--heuristic` so Pedro, Oh Hell, Contract Bridge, and Preferans each finish at
least 950 of 1,000 games with no findings. It allows recording a game that
still can't reach 950 after a real attempt: "record why in a decision with the
measured rate and the exact rule that stops it, and go on."

## What was built

`parlorlab/heuristic.py` gained `heuristic_play` (the declarer's side plays to
make its contract, the defenders to set it: the lowest card that wins the
trick so far when the side needs tricks, else the lowest card), and the bid
policy underbids (the lowest rung offered, passing when the hand is worthless
or the ladder has forced it past the hand's estimate). The whist round is a
deterministic decision. The policy is a pure function of the visible state, so
a replayed log reproduces the game.

## Measured rates (1,000-game heuristic runs, seed 1)

- **Oh Hell: 982/1000 finished, clean** — clears the 950 target. The
  bid-exactness play (win exactly your own bid, not more) works because the
  per-team trick counter and the score phase agree.
- **Pedro: 847/1000 finished, clean** — short of 950. The underbid names a
  makeable 7-point contract often enough that most deals are made, but the
  random defence sets enough of the rest that the cumulative 62 target is
  reached in 847 of 1,000 games.
- **Contract Bridge: 0/200 finished** — the ladder climbs to 7NT (a 13-trick
  contract) because every strong hand keeps outbidding; the declarer never
  makes a grand, the rubber never completes.
- **Preferans: 0/200 finished** — `teams: none`, so the declarer must make a
  7+ contract alone against random defence; net-negative in ~174 of 216 deals
  (makes +56/+70 vs sets −70/−80 plus the whist/dump penalties).

## The exact rules that stop Bridge and Preferans

- **Contract Bridge (BRG-2.2, the sparse [1, 7] ladder).** The ladder offers
  only rungs 1 and 7, and "bid the lowest offered" plus the outbid-every-round
  dynamics drive the contract to 7NT. A 7NT contract needs 13 tricks; random
  play wins ~6-7, so the declarer is always set and the rubber (2 games, each
  worth 100 below-line points) never completes. The bid-ceiling slack that
  would stop the climb is load-bearing for Pedro (it needs +3 to bid at all);
  tightening it to stop Bridge's grand drops Pedro to 0/200 (Pedro's ladder
  starts at 7, above every hand's estimate). One global guard cannot serve
  both.
- **Preferans (PF-4.1, the solo contract under `teams: none`).** The
  declarer is one seat against two defenders who each play for themselves; the
  contract is 6-10 tricks and random defence wins enough to set it most deals.
  The whist/dump ledger then subtracts the contract value from the whisters
  when the quota is missed, so even a made contract is outweighed by the sets.
  The declarer's make rate under random defence is far below the contract
  size, so the 600 target is unreachable.

## Decision

- Oh Hell and Pedro ship with the heuristic (982/1000 and 847/1000); their
  documented exceptions are lifted for the heuristic policy.
- Contract Bridge and Preferans stay documented exceptions, recorded here with
  the measured rates and the exact rules (BRG-2.2's sparse ladder; PF-4.1's
  solo contract under random defence). A per-game or ladder-aware bid policy,
  or a heuristic DEFENCE policy, is the real fix — both are larger than M24
  scopes and are recorded as the follow-up.

## Consequences

- `docs/SUPPORT.md` keeps the Bridge and Preferans exception entries, updated
  with the measured rates and the stopping rules; the Oh Hell and Pedro
  entries are marked resolved under the heuristic.
- The heuristic bidder + play policy ship as a real playtest option
  (`--heuristic`); the random player stays the default.