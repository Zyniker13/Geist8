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
