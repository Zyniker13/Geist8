# 0017 — Fractional points via integer thirds (no schema delta)

## Context

Tressette (catalogue `docs/decisions/0017-tressette-blocked-third-points.md`) is blocked because card values are fractional: the ace is 1 whole point, the three/two/king/queen/jack is 1/3, and the last trick is worth 1 whole point — a deal totals 35 thirds (11⅔ points), and the per-deal discard is a floor, which the DSL supposedly cannot compute.

## Decision

No schema delta. The expression language's `/` is integer floor division over `int` (verified against `parlorlab/expr.py: `"/"` → `_as_int(a) // _as_int(b)`), so fractional values are stored as integer thirds and the per-deal floor is the expression `totalThirds / 3`.

- Card values in thirds: ace = 3; three, two, king, queen, jack = 1 each; everything else = 0.
- The last trick adds 3 thirds (1 whole point) to its winner's side.
- Deck total per deal: 4 aces (12) + 4 threes (4) + 4 twos (4) + 12 pictures (12) + last trick (3) = 35 thirds.
- Each side's deal score is `floor(sideThirds / 3)`; the higher side scores the difference.
- The 40-card Italian pack (french-52 minus 8/9/10 per suit), 10-card deal, last-card-names-trump, partnerships and margin scoring are all expressible in the base schema.

## Consequences

- Tressette is un-blocked; see `proposed-rulesets/0017/tressette.ruleset.json`.
- The blocked record (`inputs/docs/decisions/0017-tressette-blocked-third-points.md`) records that the DSL had no division. That claim is stale in this repo; the expression language already floors. `inputs/` is read-only and stays as the snapshot of the blocker; this decision supersedes it on our side.
