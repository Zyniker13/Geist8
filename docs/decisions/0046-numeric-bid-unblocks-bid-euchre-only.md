# 0046 — The numeric-bid idiom unblocks Bid Euchre only; Pedro/Cinch and Preferans keep their own blockers

## Context

M15 (numeric bids) built `auction.numericBid` and shipped Bid Euchre
(`proposed-rulesets/0022/bid-euchre.ruleset.json`, 1,000/1,000 playtest clean).
The ROADMAP's M15 asks to "Check Pedro / Cinch (catalogue 0023) and Preferans
(catalogue 0024) for the same need, and include them if it fits."

## Decision

Neither sibling shares the two-part numeric bid, so neither is unblocked by
`auction.numericBid`:

- **Pedro / Cinch (0023)** does bid a number (7..14) plus a trump suit, but its
  decisive blocker is the **purge and replenish**: after the trump suit is named
  every player discards all their non-trump cards (a hand-composition-dependent
  count) and is dealt back to six, and the dealer picks up all the trumps from
  the undealt deck (a suit-dependent count) — a variable-count, suit-dependent
  exchange the DSL's fixed-count `exchange.*` mechanics do not evidence
  (`inputs/docs/decisions/0023-pedro-cinch-blocked-purge-replenish.md`).
- **Preferans (0024)** does bid a number (6..10) plus a trump suit, but its
  decisive blockers are the **post-declarer whist decision round** (a
  seat-restricted second decision round whose joint outcome selects among three
  hand-shapes), **play in the light** (one seat playing two hands face-up), and
  the **three-tier scoring ledger** (whist/pool/dump points with per-trick
  inter-player payments) — none of which `auction.numericBid` touches
  (`inputs/docs/decisions/0024-preferans-blocked-whist-round.md`).

Both games keep their existing decision records under Needs the Maintainer. The
numeric-bid idiom is recorded as unblocking Bid Euchre only.

## Consequences

- M15 ships Bid Euchre; Pedro / Cinch and Preferans remain blocked on their own
  (independent) mechanics, each already documented.
- `auction.numericBid` is available for any future game whose bid is a
  bidder-chosen integer count plus a suit with a strict-increase rule.