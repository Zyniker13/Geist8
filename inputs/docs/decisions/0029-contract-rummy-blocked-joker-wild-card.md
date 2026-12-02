# 0029 — Contract Rummy is blocked: the Jokers are wild cards the rank+suit card model can't hold

## Context

Contract Rummy (catalogue: `docs/CATALOGUE.md:82`) is a **meld-scoring rummy** game on a **Multiple French + Jokers** deck (2–6 players, best 4), with the note **"Per-deal required melds, buying discards."** It is a version of Rummy consisting of a series of rounds, each with a different **contract**: the players must collect a particular combination of groups and sequences before they are allowed to meld, and the contracts become progressively more demanding on each deal.

The rules (Pagat, `rummy/ctrummy.html`):

- **Deck.** **Two standard 52-card decks plus Jokers** — the number of Jokers is **one fewer than the number of players** (3 players: 106 cards, 4: 107, 5: 108). The Jokers are **wild**: "Jokers may be used in either sequences or groups, to substitute for any missing card."
- **Deal.** There are **seven rounds**. The first three rounds deal **10 cards** each; the last four deal **12 cards** each. The remaining cards form a face-down **stock**; the top card is turned face up to start the **discard pile**.
- **Melds.** A **sequence (run)** is at least **four** consecutive cards of the same suit (ace low or high, not both); a **group (set/book)** is **three** cards of the same rank. A melded sequence can be extended at either end; a group can be extended with further equal-ranking cards.
- **Contracts.** Each round has a required contract that must be fulfilled before any melding or laying off: Round 1 — two groups of 3; Round 2 — one group of 3 and one sequence of 4; Round 3 — two sequences of 4; Round 4 — three groups of 3; Round 5 — two sequences of 4 and one group of 3; Round 6 — three sequences of 4; Round 7 — four groups of 3. (The exact per-round contract list varies by profile.)
- **Buying discards.** On their turn, a player who wishes to take the top discard may do so **without** taking a penalty card from the stock, and **no one else** then has the chance to take any discards (a "buy" that pre-empts the others).
- **Joker reclamation.** If a Joker is played in a sequence, any player who holds the card it represents and has already melded their contract may, during the laying-off phase, **take the Joker** and replace it with the real card (the reclaimed Joker must be laid off in the current turn). Jokers in a group are "dead" (cannot be reclaimed).
- **Scoring.** When a player goes out, the others score penalty points for the cards left in hand; the object is to have the **lowest** score at the end of the seven rounds.

## Decision

Contract Rummy is recorded as **blocked** under Needs the Maintainer. One decisive blocker:

1. **The Jokers are wild cards the card model can't hold.** The card model is rank+suit only (`CARD_ID_RE` = `^((?:10|[A23456789JQK]))([CDHS])$`), and the deck model only supports `base`/`remove`/`add`/`copies` with rank+suit ids. The 104 playing cards (two French 52 decks) are expressible with `copies`, but the **Jokers have no suit and no rank in the model, so they can't be card ids**. The Jokers are not fixed-rank cards; they are **wild cards** whose rank and suit are determined by the meld they complete ("substitute for any missing card"). The same blocker class as **Hand and Foot** (decision 0028), **Five Hundred** (decision 0021), and **Canasta** (jokers / wild cards not expressible), and the same class as the special cards in **French Tarot** (21 trumps + the Fool) and **Königrufen / Dreiertarock** (22 trumps + the Sküs).

The rest is expressible, so the blocker is isolated to the Jokers:

- **The 104-card playing deck** (two French 52 decks) is expressible with `copies` (the same pattern as the two-deck rummy games, e.g. `rulesets/five-hundred-rummy.standard.ruleset.json` and `rulesets/pinochle.double-deck.ruleset.json`).
- **The 10-/12-card deal, the up card, and the stock** are expressible as a deal and a face-down stock with a face-up discard pile (the same pattern as the rummy games' deal/stock/discard).
- **The draw-or-discard turn** (draw the top stock or the top discard, meld, lay off, discard one) is expressible with the rummy `draw.turn` / `melding.turn` mechanics (the same pattern as `rulesets/gin-rummy.standard.ruleset.json` and `rulesets/rummy.standard.ruleset.json`).
- **The melds** (sequences of at least four of a suit in sequence, groups of three of a rank, with extension) are expressible with the rummy `meld` definitions (the same pattern as the rummy games' set/run melds).
- **The per-deal required contracts** (the seven progressively-more-demanding required melds, one per round) are expressible as a per-round required-meld condition with a round counter (the same pattern as the rummy games' required-meld / going-out conditions).
- **The buying-discards pre-emption** (a player who takes the top discard pre-empts the others) is expressible as a conditional discard-pile effect (the same pattern as the rummy games' conditional pile effects).
- **The scoring** (penalty points for the unmelded cards, lowest total over the seven rounds wins) is expressible with the rummy `score` definitions (the same pattern as the rummy games' scoring).
- **The named profiles** (the exact per-round contract list, the Joker count, the Liverpool Rummy / May I? / Shanghai Rummy / Progressive Rummy variants) are variants deferred to M6 as separate files (decision 0002), not a blocker on the standard game.

## Consequences

- Contract Rummy is not built in M5; it is listed under Needs the Maintainer in `STATUS.md`.
- A joker / wild-card extension to the schema and engine (a Joker card id, plus a mechanic for a card whose rank and suit are determined by the meld it completes) would be needed. The 104-card deck, the deal/stock/discard, the draw-or-discard turn, the melds, the per-deal contracts, the buying-discards pre-emption, and the scoring are expressible once that exists.
