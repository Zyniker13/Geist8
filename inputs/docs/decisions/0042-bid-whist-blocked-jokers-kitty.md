# 0042 — Bid Whist is blocked: jokers, a dealer-set kitty, and an auction with post-bid suit/direction declaration

- **Date:** 2026-12-02
- **Status:** accepted (blocker recorded; Bid Whist moved to Needs the Maintainer)

## Context

Bid Whist is a four-player partnership trick-taking game (two teams of two, sitting opposite). It is played with a standard 52-card deck **plus two distinct jokers** (a big joker and a little joker), for a 54-card pack. The catalogue entry (CATALOGUE.md) lists it in Wave 2, source Pagat, with the note "Uptown/downtown, no-trump, kitty; joker treatment explicit."

Three features make it distinct from the expressible Whist base:

1. **Jokers as the highest cards.** The two jokers are added to the deck and rank above the aces (the big joker above the little joker). The DSL's deck model is a fixed rank-and-suit set (`french-52`, `euchre-24`); it has no joker rank and no 54-card pack. This is the same class of blocker as Five Hundred (0021), Hand and Foot (0028), Contract Rummy (0029), and Kalooki (0030), all blocked on the joker.
2. **A dealer-set kitty.** During the deal the dealer sets aside a **kitty** of cards (the first four and last four dealt cannot be kitty; the dealer may deal kitty cards singly or in groups at any stage of the deal). The kitty is won by the player who wins the first trick, who adds it to their hand and discards an equal number. The DSL's exchange mechanics (`exchange.kitty`, `exchange.discardTo`, `exchange.pass`) are discrete phases at fixed points in the deal; a kitty whose **composition is chosen by the dealer mid-deal** and which is **awarded by the first-trick outcome** with a follow-on discard is not expressible.
3. **An auction with post-bid declaration.** Bidding goes around once; each bid is a number 3–7 plus a suffix **uptown** (high cards win), **downtown** (low cards win), or **no trump**. The bid ladder is ordered (higher number outranks lower; no-trump outranks the same number uptown/downtown; uptown and downtown of the same number are equal). The winning bidder **then** names the trump suit (for uptown/downtown) or the direction (for no trump) — a post-bid declaration. The DSL has no auction mechanic with this bid ladder and a post-bid suit/direction declaration (cf. the two-seat auction negotiation blocker, 0008, and the out-of-turn auction calls blocker, 0006).

## Decision

Record **Bid Whist** as **blocked** under Needs the Maintainer. Its defining features — **jokers as the highest cards**, a **dealer-set kitty awarded by the first-trick outcome with a follow-on discard**, and an **auction with a bid ladder and post-bid suit/direction declaration** — are not expressible in the current DSL. Do not commit a partial ruleset that drops any of these; that would be plain Whist, already covered by `whist.standard`.

This combines the joker blocker (0021/0028/0029/0030), the outcome-awarded-kitty mechanic, and the auction-with-post-bid-declaration class (0006/0008).

## Consequences

- The Bid Whist catalogue entry stays open until the DSL supports **jokers as highest cards**, a **dealer-set kitty awarded by trick outcome** with a follow-on discard, and an **auction with a bid ladder and post-bid suit/direction declaration**.
- The expressible Whist base already exists as `whist.standard`; Bid Whist is not a reskin of it.
