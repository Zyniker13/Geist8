# 0013 — Piquet is blocked: comparative per-category declaration scoring and the order-dependent repique/pique bonuses are not expressible in the DSL

## Context

Piquet (catalogue: `docs/CATALOGUE.md:62`) is a two-player, plain-trick (no-trump) game on the Piquet 32 deck (french-52 minus 2–6 per suit). Each player is dealt 12 cards, with 8 left as a talon. A deal has three parts: **discard** a number of cards and replace them from the talon, **declare** features in the hand, then **play** in tricks.

**Declaration scoring is comparative, per category.** There are four scoring categories — Point (most cards in one suit, scores the count), Sequence (longest run of consecutive cards in one suit, minimum 3: tierce 3, quart 4, quint 15, sixième 16, septième 17, huitième 18), Set (quatorze = four aces/kings/queens/jacks/tens, 14; trio = three of those, 3), and Carte Blanche (no ace or ten in the hand, 20). **Only the player with the best combination in each category scores for that category.** Equal-length points are compared by adding the face value of each card (court = 10, ace = 11); equal-length sequences are compared by their highest card; and if two combinations are precisely equal, **neither player scores** for that category.

**Two order-dependent bonuses** make it distinct:

- **Repique** — a player who scores 30 in declarations *only* before the opponent has scored anything for declarations gains 60 extra. For the repique, points are reckoned in a **strict fixed category order**: Carte Blanche, Point, Sequences, Quatorzes and trios, Points made in play.
- **Pique** — a player who scores 30 in declarations *and play* before the opponent scores anything gains 30 extra. For the pique, scores are counted in the order they actually occur.

The remaining scoring (trick cards: 10 for more tricks, 40 for capot, +1 for the last trick) and the discard-and-replace-from-talon are expressible.

## Decision

Piquet is recorded as **blocked** under Needs the Maintainer. Two independent features are not expressible:

1. **Comparative per-category declaration scoring.** Piquet scores declarations *per category*, where only the player with the best combination in each category scores, with face-value tiebreaks and an exact-tie-scores-nothing rule. The DSL's `meld.declare` mechanic computes `meldTotal()` — the **sum of the declarer's own melds** (as in pinochle, where the declarer scores their own melds) — not a per-category comparison between the two hands. There is no mechanic that compares two hands category by category and awards each category to the better combination.

2. **The repique and pique are order-dependent bonuses.** Whether a player gains the bonus depends on *when* their cumulative score crosses 30 relative to the opponent's, and for the repique the categories are reckoned in a fixed order that may differ from the order the declarations were actually made. The DSL's expression language has no ordering/sequence-of-events primitive, so a bonus conditioned on "reached 30 before the opponent scored anything" cannot be expressed.

The Piquet 32 deck (french-52 minus 2–6), the 12-card deal, the discard-and-replace-from-talon (expressible via `exchange.discardTo`), the plain-trick (no-trump) follow-suit, and the trick scoring (cards 10 / capot 40 / last trick +1) are expressible; the comparative per-category declaration scoring and the order-dependent repique/pique are the blockers.

## Consequences

- Piquet is not built in M4; it is listed under Needs the Maintainer in `STATUS.md`.
- A comparative per-category declaration mechanic (compare two hands per category, award each to the better combination, with face-value tiebreaks and exact-tie-no-score) and an order-dependent scoring bonus (a bonus conditioned on the sequence of scoring events, with a fixed category reckoning order) would be needed.
- The deck, deal, discard, trick play, and trick scoring are the expressible core; the comparative declaration scoring and the repique/pique are the blockers.
