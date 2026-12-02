# 0028 — Hand and Foot is blocked: the Jokers are wild cards the rank+suit card model can't hold

## Context

Hand and Foot (catalogue: `docs/CATALOGUE.md:81`) is a **meld-scoring rummy** game on a **Multiple French + Jokers** deck (2–6 players, best 4), with the note **"Highly variable; select named profile and expose frozen-pile rules."** It is the American rummy family game (also called "Hand and Foot Rummy"), the four-player descendant of Canasta.

The rules (Pagat, `rummy/handfoot.html`):

- **Deck.** **Two standard 52-card decks plus two Jokers** (106 cards). The Jokers are **wild**: each may be used as any card to complete a set or run, and each is worth **50 points** when melded (or **25** in some profiles).
- **Deal.** 11 cards to each of the four players (2–6 players use the same 11-card deal). The next card is turned face up to start the **discard pile** (the "up card"); the rest form a face-down **stock**.
- **Turn.** Draw the top stock card or the top discard, then **meld** any valid sets/runs and **lay off** onto existing melds, then discard one card. A player may **pick up the whole discard pile** only on their first turn and only if the up card can be used in a meld of **30 points or more** (the "30-point" rule); the whole pile is then **frozen** (no one may take it again) and the player must meld it.
- **Melds.** A **set** is three or four cards of the same rank; a **run** is three or more cards of the same suit in sequence. **Natural** melds contain no Jokers; **mixed** melds contain one or more Jokers (each Joker counts as the card it stands for). A **canasta** is a seven-card run (natural or mixed).
- **Scoring.** A player who can lay down all their cards ("go out") ends the hand; the other players count the value of the cards left in their hands (face cards 10, Jokers 50, all else pip value) and the player who went out scores the difference. Canastas and the up-card bonus are added. A running total is kept over hands to a target score.
- **Frozen pile.** Once a player takes the discard pile, it is frozen for the rest of the hand.

## Decision

Hand and Foot is recorded as **blocked** under Needs the Maintainer. One decisive blocker:

1. **The Jokers are wild cards the card model can't hold.** The card model is rank+suit only (`CARD_ID_RE` = `^((?:10|[A23456789JQK]))([CDHS])$`), and the deck model only supports `base`/`remove`/`add`/`copies` with rank+suit ids. The 104 playing cards (two French 52 decks) are expressible with `copies`, but the **two Jokers have no suit and no rank in the model, so they can't be card ids**. The Jokers are not fixed-rank cards; they are **wild cards** whose rank and suit are determined by the meld they complete (each stands for any card, and each is worth 50 points when melded). The same blocker class as **Five Hundred** (decision 0021) and **Canasta** (jokers / wild cards not expressible), and the same class as the special cards in **French Tarot** (21 trumps + the Fool) and **Königrufen / Dreiertarock** (22 trumps + the Sküs).

The rest is expressible, so the blocker is isolated to the Jokers:

- **The 104-card playing deck** (two French 52 decks) is expressible with `copies` (the same pattern as the two-deck rummy games, e.g. `rulesets/five-hundred-rummy.standard.ruleset.json` and `rulesets/pinochle.double-deck.ruleset.json`).
- **The 11-card deal, the up card, and the stock** are expressible as a deal and a face-down stock with a face-up discard pile (the same pattern as the rummy games' deal/stock/discard).
- **The draw-or-discard turn** (draw the top stock or the top discard, meld, discard one) is expressible with the rummy `draw.turn` / `melding.turn` mechanics (the same pattern as `rulesets/gin-rummy.standard.ruleset.json` and `rulesets/rummy.standard.ruleset.json`).
- **The melds** (sets of three or four of a rank, runs of three or more of a suit in sequence, natural vs. mixed) are expressible with the rummy `meld` definitions (the same pattern as the rummy games' set/run melds).
- **The 30-point take-the-pile rule and the frozen pile** are expressible as a conditional first-turn effect with a per-hand frozen flag (the same pattern as the rummy games' conditional pile effects).
- **The scoring** (hand value of the unmelded cards, the canasta bonus, the up-card bonus, the running total to a target) is expressible with the rummy `score` definitions (the same pattern as the rummy games' scoring).
- **The named profiles** (the 25- vs. 50-point Joker value, the 30- vs. 50-point take rule, the two- vs. three-Joker forms, the "frozen pile" on/off) are variants deferred to M6 as separate files (decision 0002), not a blocker on the standard game.

## Consequences

- Hand and Foot is not built in M5; it is listed under Needs the Maintainer in `STATUS.md`.
- A joker / wild-card extension to the schema and engine (a Joker card id, plus a mechanic for a card whose rank and suit are determined by the meld it completes) would be needed. The 104-card deck, the deal/stock/discard, the draw-or-discard turn, the melds, the 30-point take rule, the frozen pile, and the scoring are expressible once that exists.
