# 0031 — Chinchón is blocked: the chinchón (a run of 7 cards wins the game automatically) is not expressible in the DSL

## Context

Chinchón (catalogue: `docs/CATALOGUE.md:84`) is a **meld-scoring rummy** game on the **Spanish 40/48** deck (2–4 players, best 4), with the catalogue note **"Spanish 40/48; regional scoring and going-out rules."** It is a close variant of gin rummy, played in Spain, Uruguay, Argentina, and Cape Verde (in Uruguay it is called Conga or La Conga).

The catalogue classifies it as "Multiple French + Jokers," but the standard game uses a **Spanish 40- or 48-card pack with no jokers** (the "Multiple French + Jokers" classification is a catalogue error; the note "Spanish 40/48" is accurate). Some regional variations add 2 Jokers as wild cards, but the standard game does not.

The rules (Wikipedia, `Chinchón (card game)`, the standard version):

- **Deck.** A **Spanish 40- or 48-card pack** (no jokers). The 40-card pack is the Spanish deck (10 ranks × 4 suits, no 8s/9s/10s of the French deck); the 48-card pack is the Spanish deck with the 10s. Both are expressible via `french-52` + `remove`.
- **Deal.** **Seven cards** to each player; the remaining cards form a face-down **stock**, and the top card is turned face up to start the **discard pile**.
- **Turn.** Draw the top of the stock or the top of the discard, then **discard one** card face up. The player always keeps seven cards in hand.
- **Melds.** A **set** is three or more cards of the same rank; a **run** is three or more cards of the same suit in sequence.
- **Going out.** A player who has enough combinations may **meld** their hand cards, laying them off onto the table, whereupon the round ends. This is done when the player thinks their **deadwood** (the value of their unmatched cards) is less than the other players'.
- **Scoring.** Each player scores **penalty points** equal to the sum of the face value of the unmatched cards left in their hand. A player with **no unmatched cards** (gin) earns a bonus of **−10 points**.
- **The chinchón.** A player **automatically wins the game** if they make a **run of 7 cards** (called the chinchón). (In the Joker variation, a run with a Joker does not count as a true chinchón and does not win the game, but still allows the −10 bonus.)
- **Match.** The game ends when a player reaches **100 or more** points; the player with the **lowest score** wins.

## Decision

Chinchón is recorded as **blocked** under Needs the Maintainer. One decisive blocker:

1. **The chinchón (a run of 7 cards wins the game automatically) is not expressible in the DSL.** The catalogue-defining feature is the "going-out rules" the note calls out: a player who makes a **run of 7 cards** wins the game immediately. The DSL's melding mechanic (`melding.turn`) only supports fixed go-out conditions: `goOut.when: "wholeHandMelded"` (the whole hand is melded) and `knock.maxDeadwood` (a numeric deadwood threshold). The `end.when` expression can only reference aggregate score variables (`match.score`, `seats()`, `options`) — it cannot inspect the **structure** of the melds (a run of length ≥ 7). This is the **same blocker class as Klaverjassen's roem** (a set-pattern predicate over a trick's cards, which the DSL's trick model can't express) and **Escoba's complement-capture** (a complement-to-a-fixed-target predicate over the table cards, which the DSL's capture rules can't express).

The rest is expressible, so the blocker is isolated to the chinchón:

- **The Spanish 40/48 deck** is expressible with `base: "french-52"` + `remove` (the 40-card pack: remove the 8s, 9s, and 10s of all suits; the 48-card pack: remove the 10s of all suits). No jokers are needed in the standard game.
- **The 7-card deal, the up card, and the stock** are expressible as a deal and a face-down stock with a face-up discard pile (the same pattern as the rummy games' deal/stock/discard).
- **The draw-or-discard turn** is expressible with the rummy `melding.turn` mechanic (the same pattern as `rulesets/gin-rummy.standard.ruleset.json` and `rulesets/rummy.standard.ruleset.json`).
- **The melds** (sets of 3+ same rank, runs of 3+ same suit in sequence) are expressible with the rummy `meld` definitions.
- **The deadwood scoring** (penalty points for unmatched cards, the −10 gin bonus, the running total to a target, lowest score wins) is expressible with the rummy `score` definitions.

## Consequences

- Chinchón is not built in M5; it is listed under Needs the Maintainer in `STATUS.md`.
- A structural-meld predicate (a condition on the structure of the melds, e.g. "a run of length ≥ N exists") would be needed to express the chinchón. The Spanish 40/48 deck, the 7-card deal, the draw/discard turn, the melds, and the deadwood scoring are expressible once that exists.
- The catalogue's "Multiple French + Jokers" classification for Chinchón is a catalogue error; the standard game uses a Spanish 40/48 deck with no jokers. The note "Spanish 40/48" is accurate.
