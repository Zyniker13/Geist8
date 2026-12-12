# 0020 — Napoleon (Nap) is blocked: the trump suit is the suit of the maker's first lead, determined mid-play

## Context

Napoleon (Nap, catalogue: `docs/CATALOGUE.md:69`) is a five-card trick auction on the French 52 deck, played by 3–6 (best 4–5). There are no permanent partnerships; in each hand the high bidder (the "maker") plays against a team of all the other players. The catalogue names the game as an **auction trick** game with **misère variants**.

The rules (Pagat, `trumps/nap.html`):

- **Deal.** The dealer deals five cards to each player (three then two, or two then three). Deal and play are clockwise; the turn to deal passes to the left after each hand.
- **Bidding.** Bidding starts with the player to the dealer's left, goes clockwise, and ends with the dealer. Each player has one chance to speak and must either pass or bid more than the highest bid so far. The ascending bids are **Three** (win at least 3 tricks), **Four** (win at least 4), **Nap / Five** (win all 5), and **Wellington** (win all 5, higher reward; may only be bid after someone has bid Nap). If all pass, the hand is not played and the next dealer deals.
- **Play.** The high bidder leads the first trick and **the suit of this first card played by the bidder is trumps for the hand.** Each trick is won by the highest trump in it, or, if it contains no trumps, by the highest card of the suit led. The winner of each trick leads the next. Players must follow suit if they can; a player who cannot follow is free to play any card (trump or discard).
- **Scoring.** If the maker makes the bid, each of the other players pays the maker: Three = 3 units, Four = 4, Five (Nap) = 5, Wellington = 10. If the maker fails, the maker pays each opponent the same amount.

## Decision

Nap is recorded as **blocked** under Needs the Maintainer. One decisive blocker:

1. **The trump suit is the suit of the maker's first lead.** The trump suit is not chosen at auction or by a turned card; it is **the suit of the first card the maker plays**, which is only known once play has begun. The DSL's trick-play mechanic takes a static `trump` (a suit, a `trumpSuit()` def, or a fixed expression over deal state) that is fixed before the first trick is played. There is no accessor for "the suit of the first card led this deal" and no way to set the trump suit from a card played during play — the same blocker class as the games whose trump is fixed by a mechanism the DSL cannot evidence (French Tarot's tarot trumps, decision 0015's tarock deck; and the general "trump determined by play" class). This is the first and independent blocker, and it is the feature that defines the game.

The rest is expressible, so the blocker is isolated to the trump rule:

- **The bidding** (ascending ladder Three → Four → Nap → Wellington, highest wins, all-pass = no play) is expressible with `auction.rounds` and declarer selection, the same pattern as Pinochle's auction (`rulesets/pinochle.standard.ruleset.json`): each call sets `deal.bid[seat]`, the highest bidder becomes `deal.declarer`, and an all-pass hand leaves `deal.declarer` null (the `seat?` nullable type) so the hand is not played. Wellington's "only after a Nap" restriction is a per-call eligibility condition the auction mechanic can carry.
- **The "maker vs. field" scoring** is expressible with `teams: "none"` and per-seat scoring, the same pattern as Skat (`rulesets/skat.standard.ruleset.json`): the maker's score is the bid value times the number of opponents (positive if the maker made the bid, negative if not), and each opponent's score is the negation.
- **The deck, deal, follow-suit, and trick winner** (French 52, five cards each, `highestTrumpElseLedSuit`, winner leads) are expressible.
- **The misère variant** (a bid to lose every trick, worth 3, ranking between Two and Three) is a variant and is deferred to M6 as a separate file (decision 0002), not a blocker on the standard game.

## Consequences

- Nap is not built in M4; it is listed under Needs the Maintainer in `STATUS.md`.
- A way to set the trump suit from the suit of the first card led (a "first-lead trump" rule, or a `trump` expression that reads the first card played this deal) would be needed. The bidding, the maker-vs-field scoring, the deck/deal/follow-suit/trick-winner, and the misère variant (as a separate M6 file) are expressible once that exists.
