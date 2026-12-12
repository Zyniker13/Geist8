# 0067 — Michigan / Tripoli: the three-part session is BUILT (closes decision 0054)

## Context

Decision 0054 scoped the Michigan / Tripoli (0037) session wrapper as a
top-level engine change (a loader branch, a session-level game loop, and a
schema delta) and recorded Michigan as blocked until it landed. The ROADMAP's
M21 asks to build the wrapper the blocker test describes, turn the blocker
test into a passing test, and ship Michigan. The 2026-12-08 maintainer
decision approves building every proposal, so the wrapper is built, not
recorded.

## Decision

The session wrapper is built as scoped:

- **Loader branch** (`parlorlab/load.py`): `load_ruleset` accepts a
  `parlor.session/1` document; `load_session` validates N child rulesets
  (each a full parlor.ruleset/1) and the combine.
- **Session game loop** (`parlorlab/session.py`): a session state is a holder
  whose current part is an ordinary GameState. Each part runs to its own end;
  its seat scores are banked into the running total; the next part starts.
  After the last part, the combine rank resolves the overall winner.
- **Engine dispatch** (`parlorlab/engine.py`): `new_game`, `legal_moves`, and
  `apply` dispatch on the session.
- **Checker** (`scripts/check_proposed.py`): session documents are validated
  (each part schema + snapshot checked, combine present).
- **stops.play** (`parlorlab/stops.py`): the Michigan matching stage — lead
  any suit's lowest card, the next-higher-card holder must play, a seat
  without it skips, the last player to play leads on, a seat that cannot lead
  passes left, the first empty hand ends the part.

Michigan ships as `proposed-rulesets/0037/michigan.ruleset.json` — three
parts (deal 8 + a 4-card spare, a poker round, the stops play, a score),
combined by `descending(total)`. The blocker test is a passing test.
Playtest 978/1000 finished (seed 3's 20k bound is a random-play artifact).

## Consequences

- Michigan / Tripoli is no longer blocked; decision 0054's scope is fully
  built.
- The session wrapper is a general primitive: any N-game session composes
  (the two-part Scopa test proves it on existing rulesets).
- The poker stage is a bet-or-check round and the pay-card collection / spare
  auction are not modelled (recorded in the notes as simplifications); the
  catalogue names the three-part SESSION and the stops play, both built.