# Kalooki (proposed ruleset, proposal 0001)

**Status:** proposed — exercises `deck.jokers` + `deck.wilds`, not in the catalogue.

## Source

Rules written from the public descriptions at https://en.wikipedia.org/wiki/Kalooki and
https://www.pagat.com/rummy/kalookie.html, in our own words. No rulebook text copied.

## What it uses

- `deck: {"base": "french-52", "copies": 2, "jokers": 2}` — 104 cards + 2 jokers
  (Joker1, Joker2), via proposal 0001.
- `melding.turn` with `melds: ["set", "run"]`; the two jokers are wild in melds by
  default (jokers are always in `_wild_cards`); no `wilds` list needed.
- Default wild pricing: a melded joker counts as the card it stands for
  (decision 0030: "joker takes on point value of the card it represents"), so the
  ruleset sets **no** `wildsWorth` and no `cardValue` def — the engine's standard
  rummy values (A=1, 2–10 face, J/Q/K=10) plus the joker-as-represented-card
  behaviour come from `melding`'s defaults.
- Running score to a target of 101 across deals (hand value + deadwood),
  `score` phase after each deal, `end.afterDeal` check.

## Deliberate simplifications (naive-policy constraints)

- No "go down" minimum meld requirement; a player melds what the greedy cover finds.
- Runs of 3+ of one suit, sets of 3–4 of one rank — the standard melding engine's
  shapes; five-card Kalooki hands and the 40-point-canasta-style bonuses are not
  modelled.
- Lay-offs are not modelled; the deal ends on knock/gin/whole-hand or stock
  exhaustion like the catalogue's rummy trio.

## Playtest expectations

1,000-game playtest: all games finish (stock-exhaustion or whole-hand meld paths
both end the deal; the score target is reachable because deadwood transfers every
deal).
