# 0038 — Forty Thieves (Napoleon at St Helena)

## The game

Forty Thieves (a.k.a. Napoleon at St Helena, Big Forty, Le Cadran) is a
two-deck patience game for one player, named for the forty tableau cards. The
aim is to move all one hundred and four cards onto the eight foundations.

## Standard form built here

- **Deal:** two decks (104 cards) into ten tableau columns of four, all face
  up (the forty); the remaining sixty-four form the stock.
- **Tableau:** only the top card of each column may be moved. It may be placed
  on a lower card of the **same suit**, one card at a time.
- **Empty columns:** any card may be placed in an empty tableau column.
- **Stock:** one card at a time is drawn to the waste; the top of the waste is
  playable to the tableau or a foundation. The stock is passed through only
  once (no redeal of the waste).
- **Foundations:** eight, built up by suit from the ace to the king — two per
  suit (one per deck).
- **Match:** nine deals by default (`options.holes`, 1–18); the player with the
  fewest total moves across the deals wins.

## Sources

Pagat has no per-game page for Forty Thieves (decision 0038 records this), so
the profile cites the game's Wikipedia article (Napoleon at St Helena) and the
books it cites:

- Wikipedia: Napoleon at St Helena —
  https://en.wikipedia.org/wiki/Napoleon_at_St_Helena
- Morehead & Mott-Smith, *Hoyle's Rules of Games* (1949), p.118
- Crépeau, *The Encyclopedia of Card Games* (2001), pp.258-260
- Morehead, *Hoyle's Rules of Games* (3rd ed., 2001), p.203 (win odds ~1 in 10)

## Variants left out

- Dealing the aces to the foundations at the start.
- Building the tableau down by alternating colour instead of by suit.
- Moving built-down tableau sequences together.
- Using any card from the waste; dealing some tableau cards face down.
- Changing the number of tableau piles or cards per pile.
- The single-pack variants (Canister, Martha, etc.).

## Mechanic

`solitaire.turn` with `style: fortyThieves` in `parlorlab/solitaire.py`
(`_ft_moves`, `_ft_can_stack`): single-card moves onto a lower card of the same
suit, onto the foundations, any card into an empty column, the stock drawn one
at a time with a playable waste. The foundation rule (`_foundation_ok`) gained
a `runs` parameter (default 1, unchanged for klondike/freecell/spider; Forty
Thieves passes 2) so a suit may hold two incomplete runs — the eight foundations
of the two-deck game.

## Playtest

Plays legally end to end and conserves all 104 cards; the foundations fill
(greedy play reached 37 of 104 on the best of 30 seeds). Forty Thieves is a
hard two-deck patience game (about one deal in ten is winnable), so under naive
play it neither wins nor reaches a truly dead position — a documented exception
like klondike, freecell and spider (docs/SUPPORT.md). The match runs its full
hole count and ranks by moves.