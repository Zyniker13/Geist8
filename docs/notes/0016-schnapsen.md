# Schnapsen — design notes

Source: Pagat, "Schnapsen" (https://www.pagat.com/marriage/schn29.html).

## What it is

Two-player Austrian marriage point-trick game on the twenty-card pack
(aces, tens, kings, queens, jacks): 10 cards dealt (5 each), one face-up
card names the trump suit, the remaining 9 cards form the talon. Card
values: A=11, 10=10, K=4, Q=3, J=2. Winner of each trick leads next; until
the talon is exhausted or closed, play is loose — no follow-suit
obligation, trump wins. After each trick the winner draws the top card of
the talon, then the loser, until the talon is empty or closed. When the
talon is empty the last face-down card goes to the winner and the
face-up trump card to the loser; play becomes strict (follow suit, beat
with the best card if you can, trump if unable to follow). Instead of
leading after the second trick, a player may close the talon; after the
closing no more cards are drawn.

## Relation to the Sixty-Six form

Schnapsen is the 20-card ancestor; Sixty-Six (same proposal) adds the
nine and a 13-card talon. Both share the engine mapping
(`proposed-rulesets/0016/{schnapsen,sixty-six}.ruleset.json`): strict
play after close, score at deal end, 66/33 tiers, last-trick fallback.

## Engine mapping

- Deal: 5 cards each, turn-up last; talon size derives automatically.
- Trick strength: J<Q<K<10<A via rank chain (decision 0012: never read
  `orders.natural` positionally).
- Draw-after-trick: winner draws first, loser second, until talon
  closes (`closeStock` / `drawAfterTrick.when`, proposal 0011).
- Strict play: follow-suit + beat are enforced by `follow.mode: overtake`
  in the strict phase.
- Score phase: winner by card points; 66+ with no-trick opponent → 3,
  66+ with <33 opponent (≥1 trick) → 2, 66+ otherwise → 1; no one ≥66 →
  last trick winner scores 1.
- No in-play go-out claim; scoring at deal end (per SCH-4.2).

## Simplifications (v1, SCH-4.2)

- No trump-Jack exchange, marriages, or go-out claim.
- All scoring at deal end.
