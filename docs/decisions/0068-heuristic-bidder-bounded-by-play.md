# 0068 — M22 heuristic bidder: built, but the finish rate is bounded by random PLAY, not the bid

## Context

The ROADMAP's M22 asks for a seeded heuristic bidder (bidding from a count of
high cards and trumps) as a playtest option, run on the three naive-bidding
exceptions (Pedro, Oh Hell, Contract Bridge) until each finishes at least 950
of 1,000 games with no findings. The premise is that a uniformly random
bidder overbids and the match never reaches its target.

## What was built

- `parlorlab/heuristic.py`: the seeded heuristic bidder. It reads the legal
  bid moves (a ladder/numeric `level`, or Oh Hell's named-trick calls
  zero..five), estimates the acting seat's trick/point potential from its
  hand (high cards J/Q/K/A plus a long-suit ruffing bonus), and bids the
  lowest level at or above that estimate, passing when no level is reachable.
  It is a pure function of the hand, so the bid is deterministic given the
  deal; the game's rng seeds everything else.
- `parlorlab/playtest.py`: a `--heuristic` flag wires it through
  `playtest_ruleset` / `run_all` / `_Runner`. The random player stays the
  default for every other check.

## The finding (why 950/1000 is not reachable by a bid heuristic alone)

The heuristic bidder was measured on all three games (probes over 10-20
seeds, then the playtester):

- **Oh Hell**: 20/20 finish with the heuristic bid AND a deterministic
  `legal[0]` play policy; **0/100 with the heuristic bid and random play**.
  The bid is not the bottleneck — the random PLAY (winning the right number
  of tricks) is. A bid that matches the hand still fails when the play does
  not realise it.
- **Pedro**: 1/10 even with the heuristic bid and deterministic play. The
  declarer team wins 0 point-tricks in most deals under random play, so no
  bid — accurate or not — is makeable. The point distribution shows the
  winning team reaches 5-8 and 10-13 points only in a minority of deals.
- **Contract Bridge**: 0/10 even with the heuristic bid and deterministic
  play. The rubber never reaches 2 games; the random declarer never makes a
  contract.

The common cause: these are contract games where the DECLARER must win a
specified number of tricks against random defence. A bid heuristic can name
an accurate contract, but the random play of the declarer's own hand (and the
random defence) does not realise it. The finish rate is bounded by the PLAY
policy, not the BID policy. M22's premise (the bidder overbids) is correct
but incomplete — fixing the bid is necessary but not sufficient.

## Decision

- The heuristic bidder is BUILT and wired as a playtest option (it is a real,
  tested, deterministic policy), but the ROADMAP's 950/1000 target for all
  three games is NOT met by a bid heuristic alone, and the evidence says it
  cannot be: the limit is the random play, which M22 does not ask to change.
- The three games stay documented exceptions (their playtests cannot check
  that a game finishes under the harness's policies). This is recorded
  honestly rather than by loosening a test or special-casing a failure.
- A future milestone that adds a heuristic PLAY policy (not just a bid) for
  contract games — choosing cards to realise the contract — is the real fix;
  it is a larger change than M22 scopes and is recorded here as the follow-up.

## Consequences

- `parlorlab/heuristic.py` + the `--heuristic` flag ship as a real option.
- The three exceptions stay documented; SUPPORT.md's fix-list entries (a
  bidding policy) are corrected: the fix needs a play policy too.
- M22 is recorded as attempted-with-evidence, not complete: the bidder is
  built, the 950/1000 target is shown unreachable by a bid alone, and the
  genuine remaining blocker (a heuristic play policy) is named.