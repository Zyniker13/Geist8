# Contract Rummy (proposed ruleset, proposal 0001)

**Status:** proposed — exercises `deck.jokers` on a two-deck base, not in the
catalogue. The per-round contracts of the classic game are **not** modelled;
see simplifications.

## Source

Rules written from the public description at https://www.pagat.com/rummy/ctrummy.html,
in our own words. No rulebook text copied.

## What it uses

- `deck: {"base": "french-52", "copies": 2, "jokers": 3}` — two decks plus
  jokers (proposal 0001; the classic count is players−1, fixed at 3 here for
  the default four-player table).
- `melding.turn` with `melds: ["set", "run"]` — groups of three and runs of
  four (the run minimum is the engine's 3; see simplifications), jokers wild
  by default, no `wildsWorth` (jokers price as the card they stand for).
- Seven deals (`end.when: "deal.index >= 7"`), deadwood-only scoring, lowest
  total wins.

## Deliberate simplifications (naive-policy constraints)

- **Per-round contracts are not modelled.** Decision 0029 lists the seven
  progressively demanding required melds (two groups of 3, group+run of 4, …)
  as expressible in principle, but the melding engine has no "required meld
  before any melding" gate yet; the naive policy melds what it finds every
  round. A `meldGate`/`contracts` parameter on `melding.turn` is the future
  proposal that would close this.
- **Per-round deal sizes are fixed at 10.** The classic game deals 10 cards in
  rounds 1–3 and 12 in rounds 4–7; the deal mechanic takes a static `each`.
  A deal-index-driven packet size would come with the same future proposal.
- Runs are 3+ (engine minimum), not 4+.
- Buying discards (the pre-emption rule) and joker reclamation are not
  modelled; decision 0029 never claimed reclamation expressible.

## Playtest expectations

1,000-game playtest: all games finish across seven deals; jokers appear as wilds
in covers and price as the represented card.
