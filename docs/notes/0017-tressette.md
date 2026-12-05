# Tressette — notes

Source of truth: `inputs/docs/decisions/0017-tressette-blocked-third-points.md`
(catalogue entry; blocked on fractional scoring) — that record's claim that the
DSL had no division is stale on our side (`parlorlab/expr.py` floors with `/`),
see `docs/decisions/0017-no-schema-delta-for-fractional-scoring.md`.

## What the ruleset expresses

- 4 players, partnershipOpposite teams, Italian 40-card pack (french-52 minus
  8/9/10 per suit — sevens through aces).
- 10 cards each. Last card dealt names the trump suit.
- Card values (thirds): ace = 3; king/queen/jack/three/two = 1; other = 0.
  Last trick = 3 thirds (1 point).
- Trick play: follow suit; trump wins over side suit; higher card wins.
- Scoring: side winning the deal takes `deal.trickPoints[team] + (last trick ? 3 : 0)`,
  floored to whole points (`/ 3`). The side with the higher total scores the margin.
- End: afterDeal; first team to `options.target` (default 100).

## Deliberate simplifications

- The 40-card deck drops 8/9/10 per suit; `orders.natural` is a single chain and is
  not rank-indexed positionally for any removed rank (the strength def uses the
  canonical chain, which never sees a removed rank in play).
- `onTrickEnd` is not used for the last-trick bonus because `lastTrick.winner` is
  only set after the final `onTrickEnd` runs; the 3-thirds bonus is awarded in the
  score phase instead.
- No auction/bidding phase; bidding is not part of Tressette.
- `orders.natural` includes the removed 8/9/10 as a harmless extension of the
  canonical ladder; the ruleset never references those ranks.

## Engine facts learned while building

- The proposed `zones` required by the schema (`hand`/`trick`/`taken`):
  hand scope=seat/visibility=owner/sort=trumpFirst; trick scope=shared/public/ordered;
  taken scope=team/public/faceDown.
- `lastTrick.winner` is available in the score phase (set by `_finish_trick` after
  the final trick's `onTrickEnd` effects run) and raises if read before any trick
  completes — keep it out of onTrickEnd.
- `deal.trickPoints[team]` can be written in the play phase via `onTrickEnd`
  `add` effects and read in the score phase via `let`/`if`.
