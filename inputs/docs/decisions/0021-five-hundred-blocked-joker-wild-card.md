# 0021 — Five Hundred is blocked: the Joker is a wild card the rank+suit card model can't hold

## Context

Five Hundred (catalogue: `docs/CATALOGUE.md:74`) is a four-player partnership trick-taking game with bidding, the national card game of Australia and New Zealand. The catalogue names it as an **auction trick** game on a **French 43 incl. Joker** deck, with the **Australian profile first** and the **US double-nullo separate**.

The rules (Pagat, `euchre/500.html`, the Australian four-player version):

- **Deck.** A 43-card pack: A K Q J 10 9 8 7 6 5 4 in the red suits (hearts, diamonds — 11 ranks × 2 = 22), A K Q J 10 9 8 7 6 5 in the black suits (clubs, spades — 10 ranks × 2 = 20), and **one Joker** (the "bird"). 22 + 20 + 1 = 43.
- **Deal.** 10 cards to each of the four players, plus a **kitty of three** face-down cards in the middle.
- **Bidding.** An ascending auction (Pass, 15, 20, 25, 30, 35, 40, 45, 50, and the No-Contract / Misere / Open-Misere contracts); the highest bidder (the contractor) takes the kitty and names the trump suit (or no trumps).
- **Trump order.** When there is a trump suit, the highest trump is the **Joker**, then the **right bower** (the jack of the trump suit), then the **left bower** (the other jack of the same colour), then Ace, King, Queen, 10, 9, … down to 5 or 4. The Joker and the left bower behave as members of the trump suit for following suit.
- **Play of the Joker in no-trumps / misere / open-misere.** The contractor who holds the Joker may **nominate** which suit it belongs to (at the start of play); it then counts as the highest card of that suit. If the contractor does not hold it, or does not nominate, the Joker **belongs to no suit**: it is the highest card in the pack and wins the trick it is played to, with restrictions on when it may be played (only when void of the suit led, except that it may be led to nominate a suit not yet led, and it is illegal to lead it once all four suits have been led except on the last trick).
- **Scoring.** A cumulative team score; the contractor's score depends on the contract (the number of tricks won, with a No-Contract / Misere / Open-Misere bonus structure).

## Decision

Five Hundred is recorded as **blocked** under Needs the Maintainer. One decisive blocker:

1. **The Joker is a wild card the card model can't hold.** The card model is rank+suit only (`CARD_ID_RE` = `^((?:10|[A23456789JQK]))([CDHS])$`), and the deck model only supports `base`/`remove`/`add`/`copies` with rank+suit ids. The 42 playing cards are expressible, but the **Joker has no suit and no rank in the model, so it can't be a card id**. The Joker is not a fixed-rank trump; it is a **wild card** whose suit and rank are determined by play (highest trump when a trump suit is named; a nominated suit or no suit in no-trumps). The same blocker class as **Bid Whist** and **Canasta** (jokers / wild cards not expressible), and the same class as the special cards in **French Tarot** (21 trumps + the Fool) and **Königrufen / Dreiertarock** (22 trumps + the Sküs).

The rest is expressible, so the blocker is isolated to the Joker:

- **The 42-card playing deck** (the red and black rank+suit cards) is expressible with `base`/`remove` (french-52 minus 2, 3, and the 4s of the black suits, and minus the 2s and 3s of the red suits — i.e. red suits down to 4, black suits down to 5).
- **The kitty** (three face-down cards the contractor takes) is expressible as a shared pile via `count`, the same pattern as Skat's skat pile (`rulesets/skat.standard.ruleset.json`).
- **The bidding** (ascending ladder, highest wins, the contractor names the trump suit) is expressible with `auction.ladder` / `auction.rounds` and declarer selection, the same pattern as Skat and Pinochle.
- **The bower trump order** (right bower = jack of the trump suit, left bower = the other jack of the same colour, then Ace, King, …) is expressible with a `strength(c)` def that takes the trump suit into account (the same pattern as the custom trump orderings in the point-trick games).
- **The No-Contract / Misere / Open-Misere contracts** are variants and are deferred to M6 as separate files (decision 0002), not a blocker on the standard game.
- **The US double-nullo** is a separate profile and is deferred to M6 as a separate file (decision 0002).

## Consequences

- Five Hundred is not built in M5; it is listed under Needs the Maintainer in `STATUS.md`.
- A joker / wild-card extension to the schema and engine (a Joker card id, plus a mechanic for a card whose suit and rank are determined by play) would be needed. The 42-card deck, the kitty, the bidding, the bower trump order, and the contract variants (as separate M6 files) are expressible once that exists.
