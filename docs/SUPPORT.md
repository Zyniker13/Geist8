# Interpreter support

Rulesets in `inputs/rulesets/` that the interpreter cannot fully support,
with the reason. Entries here are the honest escape hatch from the
"100 games to a finish" bar: everything else in the catalogue plays and
finishes.

## spades.standard

- **Status:** plays legally end to end, but does not reach a finish under
  the harness's symmetric naive policies.
- **Rule:** none — the interpreter scores spades rule-exactly (verified by
  direct observation of the score effects).
- **Reason:** spades accrues bags for overtricks *and* shortfalls, so a
  game only ends when one team reaches the 100-point target. Equal naive
  players bid inaccurately (total bids ≈ 11–14 against a fixed 13 tricks)
  and, once their contracts are met, duck — but with all four seats
  ducking the leader always wins, so unwanted tricks pile up. A -100 bag
  penalty lands roughly every four deals and the score drifts to deep
  negatives forever. Nine heuristic variants (including nil calls with
  partner cover, observed paying out +100 twice in one run) all finished
  zero of eight seeds within 4k–15k moves.
- **What would fix it:** a genuinely skilled bidding policy (for example
  Monte-Carlo trick simulation) so that total bids track 13 closely and
  bags stay near zero. Out of scope for the reference harness; recorded
  for the playtester milestone.


## beggar-my-neighbor (beggar.turn)

**Status: plays legally, cannot finish as catalogued (2026-12-03).**

The mechanic itself is implemented: seats play the top card to a shared
table in turn (BMN-3.1), a rank matching the previous top takes the whole
table into the hand plus one from the stock (BMN-3.2), otherwise the pile
passes to the next seat (BMN-3.3).

The catalogue's own deal stops it: BMN-1.1 gives each seat only 5 cards
with the remaining 32 as a face-down stock, and BMN-3.2 is the ONLY rule
that draws from the stock. If a full lap passes with no rank match, every
hand empties while the stock stays full: no seat can play, no seat can
match and draw, and the end condition (`stockCount() == 0`) can never be
reached. Measured across seeds: 0/10 finishes at 4 players, 0/10 at 6,
3/10 at 8 — the dead state is common, not rare.

A real beggar-my-neighbor deal gives every player 1/4 of the deck (13
cards, no stock). Two independent causes meet here:

1. The ruleset's own deal contradicts the game it encodes (the standard
   game has no stock at all).
2. The engine needs a documented stall rule for "no seat can act and the
   end condition is unreachable" — families that hit it report it here.

**Proposal (for the schema-extension milestone):** a `stall` clause on
`end` — `stall: {when: "no seat can act", resolution: "leaderByStock"}`
or similar — so an unfinishable-by-rules deal still terminates and the
end condition evaluates once. Without it, the interpreter must either
loop forever or invent a rule the ruleset does not state.
