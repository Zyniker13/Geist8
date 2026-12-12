# 0043 — Canasta is blocked: the jokers are wild cards the rank+suit card model can't hold

- **Date:** 2026-12-02
- **Status:** accepted (blocker recorded; Canasta moved to Needs the Maintainer)

## Context

Canasta (catalogue: `docs/CATALOGUE.md`, Wave 2) is a **meld-scoring rummy** game on a **French 104 + 4 Jokers** deck (two standard 52-card decks plus four jokers), four players in two partnerships, source Pagat. The catalogue note: "Classic partnership; frozen pile and wild cards. Modern American separate variant."

The rules (Pagat, `rummy/canasta.html`):

- **Deck.** Two standard 52-card decks plus **four jokers** (108 cards). The jokers are **wild**: "Jokers may be used in either sequences or groups, to substitute for any missing card."
- **Melds.** A **set** is at least three cards of the same rank (jokers may fill in); a **run** is at least seven consecutive cards of the same suit (ace low only, no wrap, jokers may fill in). A **canasta** is a meld of seven or more; a natural canasta contains no jokers.
- **Frozen discard pile.** The discard pile is **frozen** against a partnership in three cases: it contains a wild card (joker or red three), a red three was turned up to start it, or the partnership has not yet melded. When frozen, a player may take the pile **only if they hold in hand the card that matches the top discard** (or a joker). This is a conditional, partnership-scoped, top-card-dependent draw rule.
- **Red threes.** The four red threes are **semi-wild**: they may be played only on a meld (never to the discard), and they count as a joker for the purpose of completing a canasta.
- **Scoring.** When a player goes out, the partnership scores for its melds and canastas (canasta bonuses, natural-canasta bonus) and the other partnership scores penalty points for the cards left in hand; the object is to reach a target total (typically 5000) first.

## Decision

Record **Canasta** as **blocked** under Needs the Maintainer. One decisive blocker:

1. **The jokers are wild cards the card model can't hold.** The card model is rank+suit only (`CARD_ID_RE` = `^((?:10|[A23456789JQK]))([CDHS])$`), and the deck model only supports `base`/`remove`/`add`/`copies` with rank+suit ids. The 104 playing cards (two French 52 decks) are expressible with `copies`, but the **four jokers have no suit and no rank in the model, so they can't be card ids**. The jokers are not fixed-rank cards; they are **wild cards** whose rank and suit are determined by the meld they complete. The **red threes as semi-wild** (playable only on a meld, counting as a joker for canasta completion) are the same class: a card whose role depends on the meld context.

This is the same joker / wild-card blocker class as **Contract Rummy** (decision 0029), **Hand and Foot** (0028), **Five Hundred** (0021), and **Kalooki** (0030).

The rest is expressible, so the blocker is isolated to the jokers and the red threes:

- **The 104-card playing deck** (two French 52 decks) is expressible with `copies` (the same pattern as the two-deck rummy games, e.g. `rulesets/five-hundred-rummy.standard.ruleset.json`).
- **The deal, the up card, and the stock** are expressible as a deal and a face-down stock with a face-up discard pile.
- **The draw-or-discard turn** (draw the top stock or the top discard, meld, lay off, discard one) is expressible with the rummy `draw.turn` / `melding.turn` mechanics.
- **The melds** (sets of three or more of a rank, runs of seven or more of a suit, with extension) are expressible with the rummy `meld` definitions.
- **The frozen discard pile** (conditional, partnership-scoped, top-card-dependent draw) is expressible as a conditional discard-pile effect (the same pattern as the rummy games' conditional pile effects).
- **The scoring** (meld and canasta points, canasta bonuses, natural-canasta bonus, penalty points for unmelded cards, target-total win) is expressible with the rummy `score` definitions.
- **The named profiles** (Classic vs. Modern American, the two/three/six-player versions) are variants deferred to M6 as separate files (decision 0002), not a blocker on the standard game.

## Consequences

- Canasta is not built in M5; it is listed under Needs the Maintainer in `STATUS.md`.
- A joker / wild-card extension to the schema and engine (a Joker card id, plus a mechanic for a card whose rank and suit are determined by the meld it completes, and a semi-wild card whose role depends on meld context) would be needed. The 104-card deck, the deal/stock/discard, the draw-or-discard turn, the melds, the frozen pile, and the scoring are expressible once that exists.
