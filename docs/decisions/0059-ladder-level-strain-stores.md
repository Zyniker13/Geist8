# 0059 — auction.ladder stores the winning level and strain on their own addresses

## Context

Pedro / Cinch (catalogue 0023) bids a point total (7..14) AND names a
trump suit. The shipped `auction.ladder` runs on levels × strains and
stores only the concatenated contract string (`deal.contract` =
`"11S"`), plus the declarer. Extracting the suit from the string needs a
`substring` method the DSL does not have, and the bid level is also the
scoring contract size the score phase needs as a number.

## Decision

Extend `result` with two optional store addresses: `result.level` and
`result.strain` (`parlorlab/ladder.py`, `_set_result`). When present, the
winning bid's level (int) and strain (string) are stored on those
addresses alongside the contract string and declarer. The concatenated
contract string and the existing `contract`/`declarer` stores are
unchanged, so every existing ladder ruleset (Skat) is unaffected.

A ruleset that needs one part of the bid alone — not the string — stores
it here instead of parsing. Pedro writes `"level": "deal.bid"` and
`"strain": "deal.trump"` and reads both in its purge and score phases.

## Consequences

- Pedro's bid (point total + trump suit) is expressible on the shipped
  ladder; no new bid mechanic was needed for the 7–14 ladder (decision
  0022 had already shown the numeric-bid class covers trick counts).
- The rejected alternative — a `substring`/string-method in the DSL — was
  rejected because the level/strain are already separate values at the
  store site; parsing a formatted string back apart in an expression would
  be the round-trip.
- Tests: `tests/test_ladder_result.py` (2 tests).