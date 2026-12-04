# Canasta (proposed ruleset, proposal 0001)

**Status:** proposed — exercises `deck.jokers` + `deck.wilds` + `wildsWorth`, not
in the catalogue.

## Source

Rules written from the public description at https://www.pagat.com/rummy/canasta.html,
in our own words. No rulebook text copied.

## What it uses

- `deck: {"base": "french-52", "copies": 2, "jokers": 4, "wilds": ["2C","2D","2H","2S"]}`
  — the classic 108-card canasta deck, four jokers plus four deuces as wilds
  (proposal 0001).
- `melding.turn` with `melds: ["set"]`; `wildsWorth: 50` prices every melded
  wild at 50 points (classic canasta card values).
- `deal.melded` / `deal.deadwood` seat-deal vars: the winner adds melded value,
  everyone else adds melded minus deadwood — the standard scoring shape.
- Running score to a target of 1,500 across deals, `end.afterDeal` check.

## Deliberate simplifications (naive-policy constraints)

- No partnerships (decision 0005/M5 scope), no discard-pile freezing (red threes,
  black threes, wild-card pickup rules), no minimum initial meld by score.
- **Red threes are not special.** Decision 0043 records canasta's red threes as
  "semi-wild (only meldable onto an existing meld)"; the engine treats
  `deck.wilds` ids as full wilds, so red threes are simply ordinary cards here.
  This is the one place the ruleset knowingly diverges from classic canasta; a
  per-wild "meld-only" flag would be the proposal-0002-style extension.
- "Canasta" itself (a seven-card clean meld bonus) is not scored — the greedy
  cover melds what it finds; the 1,500 target still turns over in playtests.

## Playtest expectations

1,000-game playtest: all games finish; every deal exercises jokers + four wild
deuces priced at 50.
