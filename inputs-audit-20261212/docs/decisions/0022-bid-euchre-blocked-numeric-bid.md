# 0022 — Bid Euchre is blocked: the ascending numeric bid (trick-count + trump suit) is not expressible

## Context

Bid Euchre (catalogue: `docs/CATALOGUE.md:75`) is a family of North American games based on Euchre in which the trump suit is chosen by whichever player is prepared to contract to win the largest number of tricks. The catalogue lists the deck as **French 24/32/48** (4–6 players, best 4) and names the note **"Family of profiles; do not assume one universal deck."**

The rules (Pagat, `euchre/bideuch.html`):

- **Deck.** No standardization; the variation is mostly the number of cards. The general form uses the Euchre ranks (A K Q J 10 9 per suit, the jack of the trump-colour suit removed so the left bower exists), often as a **double deck** (two of each card; the first-played of two equal cards beats the second). Specific versions: Barrie (2 decks, J Q K A only = 32 cards, 8 each), mid-western USA (48 cards: A K Q J 10 9 from two decks, 12 each), Hoosier, with-a-kitty, Racehorse, and others. Some versions omit the nines, or the nines and tens.
- **Bidding.** Each player has one chance to bid, starting to the dealer's left, clockwise, ending with the dealer. A bid is **a number of tricks (one or more) and a proposed trump suit or 'no trump'** — e.g. "4 spades" or "5 no trump". At your turn you must either pass or **bid a larger number of tricks than the previous bid**; there is no rank among suits, so an equal number in another suit cannot outbid. The highest bidder is declarer and the trump suit is the suit named in the bid (or no trumps).
- **Play.** As in Euchre: follow suit; if void of the suit led you may trump or discard at will. The highest trump is the jack of the trump suit (right bower), then the other jack of the same colour (left bower), then ace, king, queen, 10, 9; the other suits rank A K Q J 10 9 (the trump-colour suit has no jack). In no-trumps all four suits rank A K Q J 10 9. The left bower(s) count as belonging to the trump suit for following.
- **Scoring.** If the bidding side wins at least as many tricks as they bid, each side scores one point per trick won. If the bidding side fails they are **set** and lose points equal to the number of tricks they bid; the other side still scores one point per trick won. A team's overall score can be negative. Games are played to a target; a team wins only if, at the end of a hand on which they won a bid or defeated the opponents' bid, their score is at or above the target.

## Decision

Bid Euchre is recorded as **blocked** under Needs the Maintainer. One decisive blocker:

1. **The ascending numeric bid (a trick-count plus a trump suit or no-trump) is not expressible.** The defining mechanic is that each bid is a **number of tricks** (1..N, N depending on the profile) **and** a **trump suit or no-trump**, and each new bid must **exceed the previous bid's trick-count**. The DSL's auction mechanics carry either a **fixed string ladder** (`auction.ladder`, as in Skat's `levels: ["C","D","H","S","grand","null"]`) or a **single `param` per call** (`auction.rounds`, as in Euchre's `name` call with `param: "suit"`). No ruleset or example in the repo carries an **integer bid parameter**, and no call carries **two parameters** (a count and a suit). The trick-count is the thing that is compared to decide who is the high bidder and how many tricks the declarer must make, and it is a variable integer chosen by the bidder — not a fixed ladder level and not a suit. The "bid a larger number than the previous bid" comparison and the "set = lose the bid's number of tricks" scoring both read that integer. There is no DSL idiom in the repo for a bidder-chosen integer that is compared across calls and then used as a numeric contract. This is the first and independent blocker, and it is the feature that defines the game (the catalogue's own name: "the trump suit chosen by whichever player is prepared to contract to win the largest number of tricks").

A second, independent, catalogue-flagged complication:

2. **The deck is a family with no universal standard.** The catalogue cell is "French 24/32/48" and the note says "do not assume one universal deck." The general form is a double deck of the Euchre ranks (two of each card, first-played-of-equals wins), but the named versions use 32 (Barrie, J Q K A only), 48 (mid-western, A K Q J 10 9 × 2), or omit the nines / nines-and-tens, and the maximum bid (hence the bid range) differs per profile (8, 12, …). The DSL's deck model (`base`/`remove`/`add`/`copies`) can build a single named profile's deck, but the game as catalogued is a family, and the bid range is profile-dependent — so even setting the numeric-bid blocker aside, there is no single standard Bid Euchre to build.

The rest is expressible, so the blocker is isolated to the bid mechanic (and the profile choice):

- **The bower trump order** (right bower > left bower > A K Q 10 9, the left bower counting as the trump suit for following) is expressible with the exact `isRight`/`isLeft`/`suitOf`/`strength` defs the Euchre example uses (`examples/euchre.standard.ruleset.json`).
- **The trump-from-bid and declarer-from-bid** are expressible: Euchre's `auction.rounds` sets `deal.trump` from a call `param` and `deal.maker` from `onCall`, and Skat's `auction.ladder` sets `deal.declarer` from `firstToAccept`.
- **The follow-suit / void-may-trump-or-discard trick play** is the Euchre trick-play mechanic (`follow.mustFollow: true`, `winner: highestTrumpElseLedSuit`).
- **The "set" scoring** (each side scores one point per trick won; the bidding side, if it fails, additionally loses the bid's number of tricks; the score can be negative; win only by making or defeating a bid at or above the target) is expressible with the `score` mechanic's `let`/`if`/`add` effects and a `match.score` target check, the same pattern as Skat and Euchre — once the bid's trick-count is available as a deal variable.
- **The named profiles** (Barrie 32, mid-western 48, Hoosier, with-a-kitty, Racehorse) are variants and would be deferred to M6 as separate files (decision 0002), not a blocker on the standard game — but the standard game itself is the one that is blocked on the numeric bid.

## Consequences

- Bid Euchre is not built in M5; it is listed under Needs the Maintainer in `STATUS.md`.
- A way to carry a **bidder-chosen integer bid** (a trick-count) that is **compared across auction calls** to pick the high bidder and then used as a **numeric contract** in the scoring would be needed, alongside the existing suit/no-trump choice. The bower trump order, the trump/declarer-from-bid, the Euchre trick play, and the set scoring are expressible once that exists. The named profiles (Barrie, mid-western, Hoosier, with-a-kitty, Racehorse) would then be separate M6 files.
