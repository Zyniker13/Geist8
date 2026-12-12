# 0017 — Tressette is blocked: fractional card values (thirds) and the per-deal floor are not expressible in the integer-only DSL

## Context

Tressette (catalogue: `docs/CATALOGUE.md:69`) is a four-player partnership point-trick game on the Italian 40-card pack (french-52 minus 8, 9, 10 per suit). The last card dealt names the trump suit; the four players take ten tricks; each side scores the points of the cards it wins, and the higher side scores the margin.

**The scoring is fractional.** Card values in a trick are: the ace is 1 whole point, the three is 1/3, the two is 1/3, and each picture card (king, queen, jack) is 1/3; every other card is 0. The last trick is worth 1 whole point. Counting the whole deck: 4 aces (4) + 4 threes (4/3) + 4 twos (4/3) + 12 pictures (4) + last trick (1) = **11⅔ points total**. Because the total is not a whole number, the ⅔ is discarded per deal — the catalogue flags this as "card-value fractions stored in thirds."

The natural representation is to store values in integer thirds (ace = 3, three/two/picture = 1, last trick = 3; deck total = 35 thirds). Each side's deal total is then an integer number of thirds, and the whole-point score is the total **floored to whole points** (the fractional thirds discarded).

## Decision

Tressette is recorded as **blocked** under Needs the Maintainer. The blocker is the fractional scoring:

1. **The DSL is integer-only and has no division or floor.** Every `defs` expression is `-> int`; the arithmetic operators actually used across the rulesets and examples are `+`, `-`, `*`, `%`, comparisons and the ternary — there is **no division operator and no `floor`/`ceil`/`round`/`trunc` function** (verified against `rulesets/`, `examples/`, and `scripts/consistency.py`). Storing card values as integer thirds is expressible, but converting a side's total (in thirds) to the whole-point score requires floor-dividing by 3, which the expression language cannot express.

2. **The per-deal floor is the specific gap.** The whole-point score is `floor(thirds / 3)`. With no division and no floor, the ⅔ discard cannot be computed. (The alternative — flooring each side's total independently and differencing — also requires a floor.)

The 40-card deck (french-52 minus 8/9/10 per suit), the 10-card deal, the last-card-names-trump, the follow-suit trick play, and the partnership margin scoring are all expressible; the fractional card values and the per-deal floor are the blocker.

## Consequences

- Tressette is not built in M4; it is listed under Needs the Maintainer in `STATUS.md`.
- An integer-division or `floor` operator in the DSL expression language (or a scoring mechanic that accepts fractional card values and floors the deal total) would be needed.
- The deck, deal, trump naming, trick play, and margin scoring are the expressible core; the fractional (thirds) scoring and the per-deal floor are the blocker.
