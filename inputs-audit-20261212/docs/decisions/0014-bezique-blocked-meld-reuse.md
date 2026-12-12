# 0014 — Bezique is blocked: the per-card meld-reuse constraint, the Close's forced win-if-possible, and the Dix exchange are not expressible in the DSL

## Context

Bezique (catalogue: `docs/CATALOGUE.md:63`) is a two-player marriage/meld-trick game on the Bezique 64 deck — two copies of A–K–Q–J–10–9–8–7 in each suit (french-52 × 2, remove 2–6 per suit). Each player is dealt 8 cards; one card is turned up to name the trump suit and set aside as the stock's turn-up. The non-dealer leads; there is **no follow-suit obligation** before the Close (any card may be played to any lead; a trump beats a non-trump lead; the higher card of the suit led wins; if two identical cards are played, the first played wins). The trick winner draws from the stock, then the opponent, and so on until the stock is exhausted.

**Melds are declared only after winning a trick**, one meld per turn, and only before the Close. The scoring melds are: four aces 100, four kings 80, four queens 60, four jacks 40, trump marriage (K+Q of trump) 40, common marriage (K+Q of the same non-trump suit) 20, trump-jack + trump-queen 40, trump-jack + any non-trump queen 20, the **trump sequence** (A–10–K–Q–J of trump) 250, and the **Bezique** (the Queen of Spades + the Jack of Diamonds) 40 — the **Double Bezique** (both Queens of Spades and both Jacks of Diamonds) 500.

**The meld-reuse constraint** (the catalogue's named feature): a melded card may be used in other melds, but **a card can score a second time only when it is placed into a different kind of meld** — e.g. a Queen of trump may score in a trump marriage and later in a trump sequence, but it cannot score a second time in another marriage. This requires tracking, per card, which meld *kinds* it has already scored in, across turns.

**The Dix** (the seven of trump) is special: the dealer scores 10 if it is the turn-up; a player holding it may, after winning a trick, **exchange it for the turn-up trump** (scoring 10), or scores 10 when playing it to a trick.

**The Close**: when the stock is exhausted, both players take their melded cards back into hand, and for the last six tricks the play rules change — **you must follow the suit led if possible, and win the trick if possible; if you cannot follow suit, you must trump if possible.** No declarations are allowed after the Close. The winner of the last trick scores 10; the winner of all six final tricks scores 50. Aces and tens taken in tricks each score 10 (brisques). A game across hands is 1000 points.

## Decision

Bezique is recorded as **blocked** under Needs the Maintainer. Three independent features are not expressible:

1. **The per-card meld-reuse constraint.** A card may score a second time only when placed into a *different kind* of meld. This is a stateful, cross-turn, per-card, per-meld-kind constraint: it requires a ledger of, for each card, the set of meld kinds it has already scored in. The DSL's `meld.declare` mechanic computes `meldTotal()` — the **sum of the declarer's own melds** for the current declaration (as in pinochle) — and has no per-card reuse ledger and no "different kind of meld" predicate. No mechanic tracks which cards have already scored in which meld kinds across turns.

2. **The Close's forced win-if-possible.** For the last six tricks a player must follow suit if possible and **win the trick if possible** (and must trump if unable to follow). This is a **dynamic, trick-state-dependent** obligation — the set of legal plays changes as the trick fills. The DSL's trick-play mechanic expresses `follow.mustFollow` (a static follow-suit constraint) and `winner`/`strength` (who wins the trick), but has no `mustWin`/`mustBeat` constraint, and the `playAllowed`/`leadAllowed` predicates are static (they do not depend on the current trick contents). Same blocker class as Tute's forced overtake (decision 0011) and Brisca's arrastre (decision 0009).

3. **The Dix exchange.** The seven of trump may be exchanged for the turn-up trump after winning a trick (scoring 10), or scores 10 when played to a trick. This is a special-card exchange mechanic (swap a specific held card for the turn-up card) that the DSL's phase mechanics (`deal`, `trick-play`, `count-play`, `score`, `show`, `meld.declare`, `exchange.discardTo`, `auction.rounds`) do not provide.

The Bezique 64 deck (french-52 × 2, remove 2–6), the 8-card deal, the turn-up trump, the no-follow-suit trick play before the Close (a trump beats a non-trump lead; the first-played identical card wins), the stock draw, the named melds (four-of-a-kind, marriages, the trump sequence, the Bezique/Double Bezique), the brisques (Aces and tens in tricks), and the 1000-point game are expressible; the per-card meld-reuse constraint, the Close's forced win-if-possible, and the Dix exchange are the blockers.

## Consequences

- Bezique is not built in M4; it is listed under Needs the Maintainer in `STATUS.md`.
- A per-card, per-meld-kind reuse ledger (track which meld kinds each card has scored in across turns, and allow a second score only for a different kind), a dynamic `mustWin`/`mustBeat` trick-play constraint (the Close), and a special-card exchange mechanic (the Dix) would be needed.
- The deck, deal, turn-up, no-follow-suit trick play, stock draw, named melds, brisques, and 1000-point game are the expressible core; the meld-reuse constraint, the Close's forced win-if-possible, and the Dix exchange are the blockers.
