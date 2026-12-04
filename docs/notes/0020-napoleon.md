# Napoleon (proposed ruleset, decision 0020)

**Status:** proposed — decision 0020 recorded the game as blocked on the
"first-lead trump" (the trump suit is the suit of the maker's first lead).
Reconnaissance for M6 proved that rule **already expressible** with the
current mechanics: `_trick_winner` re-evaluates the `trump` expression for
every trick, and an `onCardPlayed` effect can capture the first lead into a
deal variable. The blocker is resolved by proof, with no engine change.

## Source

Rules written from the public description at https://www.pagat.com/trumps/nap.html,
in our own words. No rulebook text copied.

## What it uses

- `auction.rounds`, single round: `pass`/`three`/`four`/`nap`/`wellington`
  calls writing `deal.bid[seat]`; Wellington's `allowed` requires an
  existing Nap (`exists(s, seats(), deal.bid[s] == 5)`); bids must rise.
  After the round, `_close_auction` sets `deal.declarer` to the highest
  bidder (catalogue behaviour); a full pass triggers `allPass: redeal`.
- **First-lead trump (the 0020 blocker):**
  `"trump": "deal.firstLeadSuit"` plus
  `onCardPlayed: [{"if": "trick.number == 0 && trick.count(c, true) == 1",
  "then": [{"set": "deal.firstLeadSuit", "to": "c.suit"}]}]` and a
  `strength` def keyed on the same variable. The captured suit is the
  maker's first lead because `firstLeader: "deal.declarer"`.
- Maker-vs-field scoring with `teams: "none"`: bid value (Three 3, Four 4,
  Nap 5, Wellington 10) × (opponents count) to the maker, negated per
  opponent, mirrored by whether the maker made the bid.
- Five-card hands (3+2 packets), follow suit, `highestTrumpElseLedSuit`,
  winner leads, running per-seat score to a target.

## Deliberate simplifications (naive-policy constraints)

- **Misère (Napoleon's "Beton"/misère bid) stays out** — decision 0020
  defers it to its own variant file; it is a lose-every-trick contract
  with inverted scoring, expressible but a separate profile.
- **No doubling/chips between hands** (the stake table's doubling round is
  a table-option class); fixed unit values.
- **Wellington only after Nap** is modelled via `allowed`; the deeper
  "Blucher" doubling is not.

## Playtest expectations

All games finish; the trump suit always equals the maker's first-led card's
suit; maker pays/collects exactly ±(bid value × opponents).
