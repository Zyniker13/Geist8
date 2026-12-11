# 0014 — Bezique

## The game

Bezique is a two-player marriage/meld-trick game on the 64-card Bezique deck
(two copies of 7 through ace in each suit). Each player is dealt eight cards;
one card is turned up to name the trump suit and set aside as the stock's
turn-up. The non-dealer leads; there is no follow-suit obligation before the
Close, a trump beats a non-trump lead, the higher card of the suit led wins, and
the trick winner draws from the stock.

After winning a trick, before the Close, the winner may declare one **meld**:
four aces 100, four kings 80, four queens 60, four jacks 40, a trump marriage
(king + queen of trump) 40, a common marriage 20, the trump sequence
(A-10-K-Q-J of trump) 250, or the Bezique (queen of spades + jack of diamonds)
40. A melded card may be used in other melds, but **a card scores a second time
only when placed into a different kind of meld** (the reuse ledger).

When the stock is exhausted, the **Close**: both players take their melded cards
back into hand and for the last six tricks must follow suit and win the trick if
possible. Aces and tens taken in tricks each score 10 (brisques); the winner of
the last trick scores 10; the winner of all six final tricks scores 50. The
first player to 1000 wins.

## Why it was blocked, and how it is built

`inputs/docs/decisions/0014-bezique-blocked-meld-reuse.md` recorded that the
per-card meld-reuse constraint and the trump-dependent melds were not
expressible. Decision 0052 found the Close maps to the shipped
`follow.mode: overtake`. The remaining gaps were the trick-winner-gated meld
declaration with its reuse ledger, and naming the trump marriage's cards from
`deal.trump` (the DSL has no string concatenation).

The fixes (`docs/decisions/0057-bezique-meld-declaration-and-reuse-ledger.md`):

- a `meldDeclare` block on `trick-play` (`parlorlab/trick.py`): after winning a
  trick, before the Close, the winner may declare one meld from hand; each kind
  is `{cards, points}` or `{cardsExpr, points}` (a DSL expression for the
  trump-dependent melds);
- the **per-card reuse ledger** (`mech["meld_ledger"]`: card id -> the kinds it
  has scored in) allows a second score only in a different kind;
- `cardId(rank, suit)` (`parlorlab/context.py`) builds a card id, so the trump
  marriage names its cards with `cardId('K', deal.trump)`.

## The ruleset

`proposed-rulesets/0014/bezique.ruleset.json`:

- deck: `french-52` with `copies: 2`, minus the 2-6 (the 64-card Bezique deck);
- deal: eight to each player, one turned up to name the trump;
- play: `trick-play`, no follow-suit obligation, the trump wins, the winner draws
  from the stock, and the `meldDeclare` block offers the melds to the trick
  winner before the Close;
- score: the meld points plus the trick points (brisques);
- end: first player to reach `options.target` (1000).

## Playtest

1,000 games, seed 1: **1,000/1,000 finished, clean**.