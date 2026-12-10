# 0038 — Canfield

## The game

Canfield (US) or Demon (UK) is a patience game for one player with a very low
probability of winning (about one deal in thirty). It is a Klondike relative
with a reserve and wrapping foundations. The aim is to build all cards onto the
four foundations.

## Standard form built here

- **Deal:** thirteen cards face down into the reserve (the demon), its top card
  turned up; the next card starts the first foundation; one card to each of
  four tableau piles; the rest is the stock.
- **Tableau:** packs down in descending order and alternating colour, turning
  the corner from ace to king; cards move between piles individually or as a
  complete sequence.
- **Foundations:** four, built up in suit sequence, wrapping from king to ace;
  the remaining three foundations must be started with a card of the same rank
  as the first.
- **Stock:** dealt in packets of three face up to the waste; the top of the
  waste may be played to a foundation or the tableau.
- **Reserve:** its top card must be used whenever possible, to fill a gap on
  the tableau or build on a foundation; when the reserve is used up it may be
  refilled from the waste.
- **Match:** nine deals by default (`options.holes`, 1–18); the player with the
  fewest total moves across the deals wins.

## Sources

Pagat has no per-game page for Canfield (decision 0038 records this), so the
profile cites the game's Wikipedia article and the books it cites:

- Wikipedia: Canfield (solitaire) —
  https://en.wikipedia.org/wiki/Canfield_(solitaire)
- Parlett, *The Complete Book of Card Games* (1979), pp.149-150
- Morehead & Mott-Smith, *Hoyle's Rules of Games* (2001), "Canfield" p.25 —
  ISBN 0-451-20484-0

## Variants left out

- Chameleon (12-card reserve, three columns, down regardless of suit).
- Rainbow (down regardless of suit, one at a time, no redeals).
- Selective Canfield (five cards dealt after the reserve).
- Storehouse / Thirteen Up (deuces removed to the foundations).
- Superior Canfield, Rainbow, and the gambling house rules.

## Mechanic

`solitaire.turn` with `style: canfield` in `parlorlab/solitaire.py`
(`_canfield_moves`): the reserve's top and the waste's top are playable to the
tableau and foundations, the tableau packs down in alternating colour, and the
foundations build up in suit. The foundation rule (`_foundation_ok`) gained a
`wrap` option (Canfield wraps king-to-ace; the default stays no-wrap for
klondike/freecell/spider/yukon/forty-thieves). The deal mechanic gained a
`flipTop` param (turn a zone's top card face up in place — the reserve's demon)
and columned `each` support (deal N cards to each of M columns).

## Playtest

Plays legally end to end and conserves all 52 cards; some deals finish quickly
under greedy play (Canfield is winnable about one deal in thirty), but under
naive random play most deals run to the move bound without finishing. A
documented exception like klondike, freecell, spider, yukon, baker's dozen and
forty thieves (docs/SUPPORT.md). The match runs its full hole count and ranks by
moves.