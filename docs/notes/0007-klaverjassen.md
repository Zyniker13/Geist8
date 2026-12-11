# 0007 — Klaverjassen (Amsterdam)

## The game

Klaverjassen is a four-player partnership point-trick game on the 32-card
Piquet pack (sevens through aces). The trump suit is bid in turn; the jack and
nine of the trump suit are the highest trumps, then ace, ten, king, queen, and
the remaining cards in natural order. Each side scores the card points of the
tricks it wins plus **roem** — bonus points for the combinations its cards form.

## Why it was blocked, and how it is built

`inputs/docs/decisions/0007-klaverjassen-blocked-trick-combination-roem.md`
recorded that roem needs a predicate that inspects the *set* of cards in a won
trick for a pattern (a run of three/four in a suit, four of a kind), which the
DSL's fold primitives (`trick.sum`/`filter`/`exists`) cannot express.

The fix is two general trick-level set predicates
(`docs/decisions/0047-trick-set-predicates-roem.md`):

- `trick.hasRun(order, suit, length)` — True when the trick's cards of `suit`
  contain `length` consecutive ranks under the ruleset's declared `order` (read
  positionally via `rank_index_for`).
- `trick.hasFour(suit)` — True when four cards of `suit` are in the trick.

The roem order is a ruleset-declared `orders.roem` list, so the predicates
honor Klaverjassen's own roem ladder (A, K, Q, J, 10, 9, 8, 7).

## The ruleset

`proposed-rulesets/0007/klaverjassen.ruleset.json`:

- deck: `french-52` minus the 2-6 of each suit (32 cards);
- deal: eight to each of four;
- contract: a suit auction (`auction.rounds`, `paramValues` H/D/C/S), all-pass
  redeal;
- play: `trick-play` with the jack/nine-of-trump high defs and a `strength` def
  for the trump rank order;
- roem: an `onTrickEnd` effect adds to `deal.roem` when the trick holds a run of
  four (50), a run of three (20), or four of a kind (100), via
  `trick.hasRun`/`trick.hasFour`;
- score: the declarer's side scores its roem (plus 100 for taking all eight
  tricks);
- end: first team to reach `options.target` (500).

## Playtest

1,000 games, seed 1: **1,000/1,000 finished, clean**. The roem accumulates
during play (a run of four scores 50 into `deal.roem`), so the game's defining
mechanic is expressed, not omitted.