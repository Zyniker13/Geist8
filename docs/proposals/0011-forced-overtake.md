# 0011/0016 — Forced overtake and the closed stock

**Status:** proposal for M7. Unblocks decision 0011 (Tute's forced
trump/head rule) and decision 0016 (Schnapsen and Sixty-Six's phase-two
strict play plus the player-initiated closing).

## Problem

Two trick-play behaviours are missing:

1. **The forced overtake (Tute, and Schnapsen/Sixty-Six after the talon is
   gone or closed).** A player who can beat the best card played so far
   must play such a card. The obligation is *dynamic*: whether a card is
   legal depends on the cards already in the trick, re-evaluated as each
   card lands. Decision 0011 records this as blocked because the trick-play
   predicates looked static.
2. **The closed stock (Schnapsen/Sixty-Six).** Either player may, on their
   turn to lead, close the talon: drawing stops, and the strict
   follow-and-overtake rules take over for the rest of the deal. The
   closing is a player-initiated, mid-deal switch of two rule sets at
   once — a *choice move* inside trick-play, which the DSL has no shape
   for today.

## Reconnaissance findings (probes, 2026-12-04)

- `_play_expr` builds a fresh eval context at every `legal_moves` call and
  the `trick` view reads the live partial trick (`trick.map(x, x[1]).count()`
  returned 2 mid-trick), so predicate expressions are already
  trick-state-dynamic — decision 0011's "static" premise is outdated, but
  the expression route alone is still the wrong shape: a `must` constraint
  needs to *compare candidate cards against every alternative in the
  hand*, which an expression over `c` alone cannot do honestly.
- `hand(seat)` folds work in expressions
  (`hand(0).filter(c, c.suit == 'D').count()` → 3), but the honest
  implementation of "beats the best so far" is the trick-winner simulation
  itself, not an expression: `_trick_winner(state-with-candidate, params)`
  already resolves trump, `suitOf`, and `strength` correctly (probed:
  `4D,9D` → seat 1; adding `JD` → seat 2).

## The smallest change

### 1. `follow.mode` — the overtake

`follow` gains an optional `mode` next to `mustFollow`:

```jsonc
"follow": {"mustFollow": true, "mode": "overtake", "rule": "TUT-2.3"}
```

- **`"overtake"`** (Tute): after the follow-suit filter, if any filtered
  card would win the trick if played (`_trick_winner` on the trick plus the
  candidate returns the player's own seat), the legal set shrinks to those
  cards. When unable to follow, a trump that would win is likewise forced.
- **`"beatLed"`** (Schnapsen/Sixty-Six strict play): same shape, but the
  comparison is against the *led* card only — beat the led suit's card if
  you can, else trump it, else discard (the rule text sits in the
  ruleset's `follow` block, matching the game).
- A **gate expression** `follow.when` (default `true`) activates the mode
  mid-deal: Schnapsen's strict part starts when
  `stockCount() == 0 || deal.closed`. `mustFollow` honours the same gate
  (Schnapsen part one has no follow obligation at all), so `mustFollow`
  becomes either `true`, `false`, or `{...}`-free with `when` deciding.

Implementation is a filter inside `_legal_cards` (no new move kinds, no
new scopes): for each candidate, simulate `trick + [(seat, card)]` through
the existing `_trick_winner` and keep the winners. Naive players pick from
the legal set as today.

### 2. `closeStock` — the player-initiated closing

A new optional trick-play param adds a non-card action to the legal moves:

```jsonc
"closeStock": {"allowed": "seat == turn && !deal.closed", "sets": {"deal.closed": true}, "rule": "SCH-3.4"}
```

- `legal_trick_moves` adds one `{"seat": turn, "close": true}` move when
  `allowed` evaluates true (the leader's turn only, via `seat == turn`).
- `apply_trick_move` accepts the close move, runs its `sets` (ordinary
  var writes, so `deal.closed` is a normal deal var), and logs
  `{"event": "close", "seat"}`.
- `drawAfterTrick` gains `when` (default `true`): Schnapsen sets
  `"when": "!deal.closed"`, stopping the draw after the closing.
- The strict rules come from `follow.when` reading the same var.

### 3. The trump-Jack exchange (0016's third blocker)

The exchange is a turn-restricted swap of a held card for the turn-up.
`exchange.kitty` is a discrete phase; the exchange here happens *between*
tricks at the leader's option. This milestone treats it as a second
`closeStock`-style action on the trick-play phase:

```jsonc
"swapTurnup": {"allowed": "contains(hand(seat), trumpJack()) && !deal.closed",
               "take": "turnup", "give": "trumpJack", "rule": "SCH-3.2"}
```

Legal set gains one `{"seat": turn, "swap": true}` move; the applier
exchanges the two cards and logs `{"event": "swap"}`. (Decision 0016's
"conditional turn-restricted special-card swap" class is therefore closed
by the same action shape as the closing, not by a new phase.)

## What each game then needs

- **Tute** (`proposed-rulesets/0011/`): spanish-40 deck (french-52 minus
  8/9/10), 10-card deal, trump by last card dealt, `follow {mustFollow,
  mode: "overtake"}`, card values A 11/3 10/K 4/horse 3/J 2, +10 last
  trick, king-and-horse 20/40 declarations scored the belote way
  (`holderOf` pairs at score time). Four-player fixed partnerships.
- **Schnapsen** (`proposed-rulesets/0016/`): 20-card pack, 3+1+2 deal with
  10-card talon, trick-and-draw, marriages (deferred scoring stays out —
  see scope), `closeStock`, `swapTurnup`, `follow {when: strict-part,
  mode: "beatLed", mustFollow: when}`. Going-out claims stay out of v1
  (below).
- **Sixty-Six** (`proposed-rulesets/0016/second file`): same shape on the
  24-card pack with the 9-of-trump exchange.

## Scope and what stays out

- **Deferred marriage scoring** (meld points that count only after the
  melder takes a trick) is its own contingent-declaration class — the
  naive policy can't be trusted to model the timing honestly, so Schnapsen
  v1 scores marriages at declaration and records the simplification.
- **Going out / claiming 66** with threshold scoring and false-claim
  penalties is a mid-game claim class (0016's fifth blocker); v1 plays the
  deal out to the last trick and scores at deal end. Recorded, not hidden.
- **Brisca's arrastre** (0009) is *not* this proposal: it is a
  call-triggered forced play mid-trick, which needs the out-of-turn speech
  machinery (M8's 0006 class) on top.

## Alternatives considered

- **Express must-beat as a `playAllowed` expression** folding `hand(seat)`.
  Rejected: it re-implements trick-winner logic in ruleset expressions
  (trump, `suitOf`, rank order) for every game, and a predicate can only
  *filter*, so the "if you cannot beat, anything goes" fallback would need
  a second self-referential clause per game. The simulation in the engine
  is one implementation shared by all three games.
- **Model closing as two phases** (loose play phase, strict play phase)
  with a `when` hand-off. Rejected: the deal's *draw* state and the
  *activation moment* (the leader's choice, mid-play) don't align with
  phase boundaries — the same trick sequence continues across the switch,
  and a phase break would reset the rotation and re-run `_on_phase_enter`
  mid-deal.
- **A `mustBeat` boolean on `follow`** instead of `mode`. Rejected: Tute
  (beat the best card overall) and Schnapsen (beat the led card) are
  different obligations; a boolean can't carry both, and the mode names the
  rule the way the sources do.
