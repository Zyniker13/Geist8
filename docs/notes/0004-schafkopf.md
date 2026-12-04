# Bavarian Schafkopf (proposed ruleset, proposal 0004)

**Status:** proposed — exercises the post-bid declarer-choice rounds
(proposal 0004: `rotateTo` + `skipWhen` + round-level `allPass`) together
with M5's `players.teams: "assigned"`. Not in the catalogue; decision 0004
records the declarer post-bid choice as the blocker.

## Source

Rules written from the public description at https://www.pagat.com/schafkopf/schafkopf.html,
in our own words. No rulebook text copied.

## What it uses

- `auction.rounds` with **two rounds**:
  1. `announce` — any seat may `rufer` (Rufer/Sauspiel) or `solo`; a
     round-level `allPass: {"action": "redeal"}` throws the hand in when
     nobody announces (only fires when every call was a `pass`).
  2. `call` — `rotateTo: "deal.declarer"` opens the round at the
     declarer; `skipWhen: "seat != deal.declarer"` surfaces an implicit
     skip move for everyone else (logged as `{event: skip}`), so the
     declarer's speech cannot dead-end. `callAce` (`paramValues` C/D/S —
     hearts is the Rufer trump, so its ace cannot be called) writes
     `deal.calledSuit`; `nameTrump` writes it for a Solo.
- `players.teams: "assigned"` (proposal 0005): the play phase's `before`
  effects set `seat.team[s]` — declarer plus the holder of the called ace
  on team 1 (Rufer), declarer alone on team 1 (Solo), everyone else team 0.
  `partner()`/`opponents()` and the taken piles follow the map.
- Trump order via a static `strength` def: Ober (Q) and Unter (J) of every
  suit, then the trump suit's aces down; hearts is the Rufer trump, the
  named suit is the Solo trump.
- Deal scoring: declarer's side needs 61 of 120 card points; winners score
  1 game point each deal, target 11.

## Deliberate simplifications (naive-policy constraints)

- **One speech, no overcalls** — the first announcement wins the auction;
  the real game's raising ladder (doubler, Weiter-Solo ladder) is the
  numeric-bid class and stays out of v1.
- **Tout/Sie are not separate contracts** (play-alone-for-double classes
  with their own pass rules); the core Rufer/Solo pair is what decision
  0004 names as the game's defining blocker.
- **No Kontra/Re** (out-of-turn doubling is decision 0006's class), no
  Schneider marks, no stock chips (Ramsch/Weber), no card-showing bonuses.
- Playtests run with the engine's naive random players under the
  auction-greedy policy; 1,000 games finish with the target reached.

## Playtest expectations

All games finish; every played deal assigns the partnership from the
called ace (Rufer) or leaves the declarer alone (Solo); the thrown-in
redeals leave the next auction able to announce (deal-var reset).
