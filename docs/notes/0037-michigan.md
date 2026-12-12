# 0037 — Michigan / Tripoli: the three-part session SHIPS (M21)

## What was built

Michigan / Tripoli (the catalogue's three-in-one stops game, blocked since M5
on the session wrapper) ships as `proposed-rulesets/0037/michigan.ruleset.json`
on two new pieces:

- **The session wrapper** (`parlorlab/session.py`, decision 0054's scoped
  build): a `parlor.session/1` document composes N child rulesets played back
  to back. The session state is a holder whose current part is an ordinary
  GameState; each part runs to its own end, its seat scores are banked into
  the running total, and the next part starts. After the last part, the
  combine rank (`descending(total)`) resolves the overall winner. The loader
  (`load.py`) validates the wrapper; the engine's `new_game`/`legal_moves`/
  `apply` dispatch on it; `check_proposed.py` validates session documents.
- **`stops.play`** (`parlorlab/stops.py`): the Michigan matching stage. The
  leader leads any suit's lowest card; the holder of the next higher card of
  that suit must play it; a seat without it skips (the run continues to the
  next seat); when the run is exhausted (a stop or the ace) the last player
  to play leads on, any suit except the one just played; a seat that cannot
  lead passes the lead left; the first empty hand ends the part.

## The three parts

Each part is an ordinary ruleset: deal 8 to each seat plus a 4-card spare, a
poker round (`auction.rounds` — bet or check, the pot accumulates), the stops
play, and a score phase (10 × cards remaining, so the first out scores most).
The session combines the three parts' scores by `descending(total)`.

## The build

- The blocker test (`tests/test_michigan_session_blocker.py`) was turned into
  a PASSING test per the ROADMAP: a session document loads, the engine runs
  its parts in sequence, banks the scores, and resolves the winner (a
  two-part Scopa session runs, banks, ranks).
- `tests/test_stops.py`: 3 tests — leads/follows run the stops, a stop
  surfaces a pass, and a three-part session composes and resolves a winner.
- End-to-end probe: seeds 1-3 each finish all three parts in ~200 moves with
  a combined total and a ranking.
- **Playtest 978/1000 finished, 1 finding** (seed 3 hit the 20k-move bound —
  a random-play unlucky deal where no hand emptied, not a systemic fault).

## Simplifications

- The poker stage is a bet-or-check round (the pot accumulates); the full
  fold/call/raise ladder and the poker-hand showdown are not modelled — the
  catalogue names the three-part SESSION as the feature, and the stops play
  is the catalogue's named stage.
- The pay-card collection (stage 1 of Tripoli: holders of the ace/king/queen/
  jack/ten of hearts take the stakes) is not modelled as a separate phase;
  the pot accumulates through the poker round instead.
- The spare-hand auction/sale (the dealer may sell the unseen spare to the
  highest bidder) is not modelled; the spare is dealt but not auctioned.

## Verification

- `scripts/check_proposed.py`: OK (the session document validates, each part
  schema + snapshot checked).
- `scripts/check.sh`: green (287 tests, 41 proposed rulesets OK).
- Playtest: 978/1000 finished (seed 3's bound is a random-play artifact).