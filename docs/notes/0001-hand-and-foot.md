# Hand and Foot (proposed ruleset, proposal 0001)

**Status:** proposed — exercises `deck.jokers` + `deck.wilds` + `wildsWorth`, not
in the catalogue.

## Source

Rules written from the public description at https://www.pagat.com/rummy/handfoot.html,
in our own words. No rulebook text copied.

## What it uses

- `deck: {"base": "french-52", "copies": 2, "jokers": 4, "wilds": ["2C","2D","2H","2S"]}`
  — 108 cards, the four deuces and four jokers act as wilds (proposal 0001).
- `melding.turn` with `melds: ["set"]`; `wildsWorth: 50` prices every melded wild
  at 50 (decision 0028's "jokers and deuces 50 points").
- A `deal.melded` seat-deal var (engine writes it in `_record_deadwood` alongside
  `deadwood`) so the score phase can add melded value and subtract deadwood —
  the catalogue's gin-style scoring only had the deadwood half.
- Running score to a target of 500 across deals, `end.afterDeal` check.

## Deliberate simplifications (naive-policy constraints)

- No partnership bookkeeping (decision 0005/M5 scope): played 2–4 seats as
  individuals.
- No "clean/dirty book" distinction, no seven-card canasta requirement, no
  discard-pile pickup, no foot pickup rules — the deal ends on whole-hand meld
  or stock exhaustion like the catalogue's rummy trio; the foot zone is dealt
  but not picked up in the naive policy's play.
- No minimum meld points per round (the classic 50/90/120 thresholds).

## Playtest expectations

1,000-game playtest: all games finish; wild pricing (`wildsWorth: 50`) exercised
in every deal's meld cover and deadwood sums.
