# 0006 — Out-of-turn auction calls (the coinche)

**Status:** proposal for M8. Unblocks decision 0006 (Coinche / Contrée's
out-of-turn doubling) and the same blocker class in Klabberjass's
Kontra/Re/Schenken (decision 0018) and Mus's envite/órdago (decision 0012,
whose vying/showdown half stays out).

## Problem

`auction.rounds` is strictly turn-based: `legal_auction_moves` offers moves
only to the seat the rotation points at, and `apply_auction_call` advances
that rotation on every call. Some auctions let a player act **at any moment
while the auction is open**, without waiting for their turn:

- **Coinche:** any player may double the opponents' standing bid (coinche)
  out of turn; a coinche ends the bidding except for a surcoinche (redouble)
  in reply. A capot bid cannot be doubled. Decision 0006 records that
  forcing the coinche onto the turn order would be a different game (the
  "Bridge-like" variant), so the timing itself is the missing feature.
- **Klabberjass Kontra/Re/Schenken:** the same out-of-turn double/re-double
  and a give-up offer, said before the first trick rather than mid-auction.
- **Mus envite/órdago:** out-of-turn challenges in the betting rounds (the
  vying/showdown mechanic is a second, independent blocker and stays out).

## The smallest change

One optional block on `auction.rounds` params — **`anyTime`**:

```jsonc
"anyTime": {
  "calls": [
    {"id": "coinche",
     "allowed": "team(seat) != team(deal.declarer) && !deal.coinched",
     "sets": [{"set": "deal.coinched", "to": "true"},
              {"set": "deal.multiplier", "to": "2"}],
     "rule": "CCH-2.3"}
  ],
  "closes": "deal.coinched",        // expr: auction ends when this holds
  "after": "surcoinche-round"       // optional: the round id to open next
}
```

- **`calls[]`** reuse the existing call shape (`id`, `allowed`, `sets`,
  `param`/`paramTo`, `rule`) — nothing new to validate.
- **`allowed`** is evaluated with `seat` bound to each candidate seat, not
  the turn seat; the seat can still act when it is *not* their turn.
- **`closes`** (expr, default absent): when a call lands and the expression
  holds, the auction closes (`_close_auction`) — the coinche ends the
  bidding.
- **`after`** (round id, default absent): instead of closing outright, the
  rotation jumps to this round (`rotateTo` semantics from proposal 0004),
  where a surcoinche round lives. If that round then closes by its own
  `endWhen`/fall-through, the auction ends normally.

Engine surface (all inside `parlorlab/auction.py`):

1. `legal_auction_moves`: union the turn seat's moves with, for **every**
   seat, the `anyTime` calls whose `allowed` holds for that seat. Move
   objects carry the acting seat, so the applier can tell them apart.
2. `apply_auction_call`: an `anyTime` call runs its `sets` with `seat`
   bound to the acting seat, logs `{"event": "call", "seat": …}`, does
   **not** advance the rotation, then evaluates `closes` (close or jump to
   `after`). The turn-based bidding continues unchanged otherwise.
3. The implicit-skip path is untouched: a full circuit of passes still
   closes the auction as today.

Naive players pick uniformly among legal moves, so a coinche fires with
whatever probability its `allowed` gate admits — enough to exercise the
path in playtests without a bidding policy.

## Scope and what stays out

- **Mus's vying/showdown** (comparing hands across four categories) is a
  separate mechanic and stays blocked (decision 0012); only its
  out-of-turn-challenge half is unblocked here.
- **Schenken's give-up offer** changes play flow (the offered side must
  accept or decline out of turn too); it fits `anyTime` + a follow-up
  round, but Klabberjass's ruleset keeps it out of v1, as decision 0018
  already records the score rule separately.
- **Mid-trick speech** (Brisca's arrastre, decision 0009) is not auction:
  it needs the same seat-anytime *surface* applied to trick-play, which is
  a separate proposal if it ever comes.

## Alternatives considered

- **A second concurrent phase** (an "interrupt" phase running alongside
  the auction). Rejected: the engine has no concurrent-phase concept;
  every phase is entered and left in sequence, and adding concurrency for
  one param block is disproportionate.
- **Modelling the coinche as an ordinary round with
  `rotateTo: "opponents"`**. Rejected: it still serialises the speech into
  the turn order — the whole point of the coinche is that it can be sprung
  at any moment, ending the auction before the other seats speak. Decision
  0006 explicitly rejects this as a different game.
- **A `doubles` block on the standing bid** (declarative, no moves).
  Rejected: the coinche is a *speech act* with an order of precedence
  (coinche → surcoinche → end), and the playtester must see it as a move
  to exercise it.
