# 0039 — Golf is its own mechanic, not the klondike family

## Context

M13's first shipped ruleset (`proposed-rulesets/0038/golf.standard.ruleset.json`)
modelled Golf as a klondike variant: a 1-2-3-4-5-6-7 tableau, a waste, and
four suit foundations built ace-up. That is not Golf. The maintainer's
2026-12-08 correction (ROADMAP.md) states the real game: seven columns of
five, no foundations, one pile played one rank up or down, no wrap. The
sources back it (Wikipedia's "Golf (patience)", citing Parlett's *Card
Games for One*, Bathe's *Card & Dice Games*, and Morehead's *Hoyle's Rules
of Games*; Pagat has no per-game page, so its per-game links in proposal
0038 are dead — recorded in decision 0038).

The klondike `solitaire.turn` mechanic cannot express Golf: its foundation
rule is per-suit ace-up building, its stock draws to a waste you then play
from, and its deal is an ascending staircase. Golf's pile is a single
rank-adjacent stack, its stock is turned only when nothing plays, and its
columns are uniform.

## Decision

Add a second solitaire mechanic, `solitaire.golf`, rather than bend
`solitaire.turn`:

- **Pile rule** (`_golf_pile_ok`): a column top joins the pile when its
  rank is exactly one above or below the pile's top, any suit, no wrap.
  A king closes the pile — nothing plays on a king (Wikipedia, citing
  Parlett and Bathe).
- **Turn rule**: the stock is turned onto the pile one card at a time only
  when no column top can be played. No redeal; the standard game never
  recycles (a `recycle` option, default off, covers the variant).
- **End**: the deal is over when the stock is empty and no column top can
  be played (`golf_done`), scored by the cards left in the columns; a
  nine-hole match ranks by total (`options.holes`, default 9).
- **Id**: the ruleset is `golf.patience`, not `golf.standard`. The
  snapshot's `golf.standard` is a different, multiplayer draw-and-discard
  game; sharing the id made `EXCEPTION_IDS` give the patience game the
  400-move exception bound (a real nine-hole match needs up to 408 moves)
  and masked it as "clean 0/1000". A distinct id ends the shadowing.
- **Fold**: `zoneAll(zid)` reads every instance of a columned zone (the
  tableau's owners 0..6 count whole); `zone(zid)` reads one instance, which
  is why the first scoring attempt read 0.

## Consequences

- Golf plays to a real finish: 1000/1000 seeded matches end with the stock
  exhausted and nothing playable, scored, within the default bound. The
  M13 "clean" criterion (every game ends in a win or a dead position, never
  an error or a loop) is met for Golf.
- `golf.standard` leaves `EXCEPTION_IDS`; the snapshot's multiplayer golf
  finishes in ≤268 moves and stays clean under the default bound.
- Baker's Dozen and Forty Thieves keep the klondike family for now; the
  maintainer's corrections for them (thirteen columns of four, ten columns
  of four from two decks, no stock / no foundations) are the next M13
  steps and may need their own mechanic decisions.