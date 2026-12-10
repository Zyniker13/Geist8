# 0038 — Baker's Dozen

## The game

Baker's Dozen is a patience game for one player, named for the thirteen
columns (a baker's dozen). The aim is to build all fifty-two cards onto the
four suit foundations.

## Standard form built here

- **Deal:** thirteen columns of four cards, all face up (52 cards). A king
  dealt into the top or middle of a column is placed on its bottom before
  play; two kings mixed into one column keep their order.
- **Tableau:** only the top card of each column may be moved. It may be
  placed on a higher rank **regardless of suit**, one card at a time.
- **Empty columns:** once all cards are taken out of a column, the column is
  never filled again.
- **Foundations:** four, built up by suit from the ace to the king.
- **No stock.** The deal is won when all cards are on the foundations; it is
  lost when no card can be played.
- **Match:** nine deals by default (`options.holes`, 1–18); the player with
  the fewest total moves across the deals wins.

## Sources

Pagat has no per-game page for Baker's Dozen (decision 0038 records this), so
the profile cites the game's Wikipedia article and its cited sources:

- Wikipedia: Baker's Dozen (card game) —
  https://en.wikipedia.org/wiki/Baker%27s_Dozen_(card_game)
- PySolFC rules: https://pysolfc.sourceforge.net/doc/rules/bakersdozen.html
- Morehead, *Hoyle's Rules of Games* (3rd ed., 2001), "Baker's Dozen" p.199 —
  ISBN 0-451-20484-0

## Variants left out

- Spanish Patience (any card fills an empty space; some sources build
  foundations up regardless of suit).
- Castles in Spain (castle layout, half-open, alternating colour, sequences).
- Good Measure (two aces pre-placed, ten columns of five).
- Portuguese Solitaire (empty columns filled with kings only).
- Bisley (foundations up from ace and down from king).
- Dick's 1883 original (columns dealt face down, only the top turned).

## Mechanic

`solitaire.turn` with `style: bakersDozen` in `parlorlab/solitaire.py`
(`_bakers_moves`, `_bakers_can_stack`): single-card moves onto a higher rank
any suit, onto the foundations, never into an empty column. The deal mechanic
gains a `kingsToBottom` packet option (`parlorlab/deal.py`) for the king-sink
rule.

## Playtest

Plays legally end to end; under naive play most deals do not reach a win or a
truly dead position (Baker's Dozen is a hard patience game — about one deal in
two is winnable, but only with deep search), so it is a documented exception
like klondike, freecell and spider (docs/SUPPORT.md). The match runs its full
hole count and ranks by moves. 1,000-game playtest: clean.