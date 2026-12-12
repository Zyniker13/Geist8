# 0030 — Kalooki / Kalookie is blocked: the Jokers are wild cards the rank+suit card model can't hold

## Context

Kalooki / Kalookie (catalogue: `docs/CATALOGUE.md:83`) is a **meld-scoring rummy** game on a **Multiple French + Jokers** deck (2–6 players, best 4), with the note **"Explicit national profile; wild cards."** It is a rummy game in which the players draw and discard, trying to meld (lay down) their 13 cards by forming them into sets of equal-ranked cards and runs of consecutive cards of a suit.

The rules (Pagat, `rummy/kaluki1.html`):

- **Deck.** **Two standard packs of cards plus two Jokers** — 106 cards in all. The Jokers are **wild**: "When used in a meld to substitute for another card, the joker takes on the point value of the card it represents."
- **Point values.** Ace 11; King, Queen, Jack, Ten 10; 2–9 face value; **Joker 15** (when in a hand at the end of play; in a meld it takes the value of the card it represents).
- **Deal.** 13 cards to each player.
- **Turn.** Draw the top stock card or the top discard, meld any valid sets/runs and lay off onto existing melds, then discard one card.
- **Melds.** A **set** is three or four cards of the same rank; a **run** is three or more cards of the same suit in sequence.
- **Calling up.** The hand is won by the first player who melds all their cards ("calling up"); the others score penalty points for the cards remaining in their hands.
- **Match.** A running total is kept; the first to reach the target (or the lowest total at the end) wins.

## Decision

Kalooki / Kalookie is recorded as **blocked** under Needs the Maintainer. One decisive blocker:

1. **The Jokers are wild cards the card model can't hold.** The card model is rank+suit only (`CARD_ID_RE` = `^((?:10|[A23456789JQK]))([CDHS])$`), and the deck model only supports `base`/`remove`/`add`/`copies` with rank+suit ids. The 104 playing cards (two French 52 decks) are expressible with `copies`, but the **two Jokers have no suit and no rank in the model, so they can't be card ids**. The Jokers are not fixed-rank cards; they are **wild cards** whose rank and suit are determined by the meld they complete ("substitute for another card"). The same blocker class as **Hand and Foot** (decision 0028), **Contract Rummy** (decision 0029), **Five Hundred** (decision 0021), and **Canasta** (jokers / wild cards not expressible), and the same class as the special cards in **French Tarot** (21 trumps + the Fool) and **Königrufen / Dreiertarock** (22 trumps + the Sküs).

The rest is expressible, so the blocker is isolated to the Jokers:

- **The 104-card playing deck** (two French 52 decks) is expressible with `copies` (the same pattern as the two-deck rummy games, e.g. `rulesets/five-hundred-rummy.standard.ruleset.json` and `rulesets/pinochle.double-deck.ruleset.json`).
- **The 13-card deal, the up card, and the stock** are expressible as a deal and a face-down stock with a face-up discard pile (the same pattern as the rummy games' deal/stock/discard).
- **The draw-or-discard turn** (draw the top stock or the top discard, meld, lay off, discard one) is expressible with the rummy `draw.turn` / `melding.turn` mechanics (the same pattern as `rulesets/gin-rummy.standard.ruleset.json` and `rulesets/rummy.standard.ruleset.json`).
- **The melds** (sets of three or four of a rank, runs of three or more of a suit in sequence) are expressible with the rummy `meld` definitions (the same pattern as the rummy games' set/run melds).
- **The scoring** (penalty points for the unmelded cards, a running total to a target) is expressible with the rummy `score` definitions (the same pattern as the rummy games' scoring).
- **The named profiles** (the explicit national profile, the exact point values, the calling-up / target-score rules) are variants deferred to M6 as separate files (decision 0002), not a blocker on the standard game.

## Consequences

- Kalooki / Kalookie is not built in M5; it is listed under Needs the Maintainer in `STATUS.md`.
- A joker / wild-card extension to the schema and engine (a Joker card id, plus a mechanic for a card whose rank and suit are determined by the meld it completes) would be needed. The 104-card deck, the 13-card deal / up card / stock, the draw-or-discard turn, the sets/runs, and the scoring are expressible once that exists.
