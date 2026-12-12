# 0015 — Königrufen is blocked: the Austrian Tarock 54 deck (22 trumps + the Sküs) is not expressible in the rank+suit card model

## Context

Königrufen (catalogue: `docs/CATALOGUE.md:65`) is a four- (or five-) player Austrian Tarock point-trick game with bidding, on the **Austrian Tarock 54** deck. The deck is five suits: 8 each of Clubs, Spades, Hearts and Diamonds, and **22 trumps (tarocks)** — the highest, the **Sküs**, looks rather like a Joker; the second-highest trump (XXI) is the **Mond**; the lowest trump (I) is the **Pagat**. The black suits rank K, Q, Knight, Jack, 10, 9, 8, 7; the red suits rank K, Q, Knight, Jack, 1, 2, 3, 4. Card values: kings 5, Sküs/XXI/I 5, queens 4, knights 3, jacks 2, all others 1; the pack totals 70 card points (counted in sets of three, subtracting 2 per set). Players bid to decide the declarer; in some contracts the declarer plays alone, in others the declarer **chooses a partner by calling a king** (hence "Call the King"); the declarer's side wins a positive contract by taking at least 36 of the 70 points. There are many contracts (positive, Farbensolo, negative) and bonuses for feats (e.g. winning the last trick with the lowest trump), some announced in advance.

## Decision

Königrufen is recorded as **blocked** under Needs the Maintainer. The blocker is the **deck**: the 22 trumps (numbered, with the special Sküs, Mond and Pagat) and the Sküs (Joker-like) cannot be represented. The card model is rank+suit only (`CARD_ID_RE`), and the deck model only supports `base`/`remove`/`add`/`copies` with rank+suit ids — so the 22 trumps and the Sküs have no card id. This is the **same blocker class as French Tarot** (the 78-card pack's 21 trumps + the Fool) and the same as Bid Whist / Canasta (special cards the rank+suit model can't hold). A special-card / tarot-trump extension to the schema and engine would be needed before Königrufen (or any tarot game on this deck) could be built.

The called-king partnership, the bidding/contracts, the 70-point counting, and the point-trick play are the expressible core once the deck is available; the tarot deck is the first and independent blocker.

## Consequences

- Königrufen is not built in M4; it is listed under Needs the Maintainer in `STATUS.md`.
- Dreiertarock (catalogue: `docs/CATALOGUE.md:68`), also on the Tarock 54 deck, is blocked by the same deck blocker and will be recorded together.
- A tarot-trump / special-card extension to the schema and engine is the prerequisite for Königrufen, Dreiertarock, and French Tarot.
