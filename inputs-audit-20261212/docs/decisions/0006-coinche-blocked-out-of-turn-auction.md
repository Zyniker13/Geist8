# 0006 — Coinche is blocked: the auction is turn-based, but coinche is out-of-turn

- **Date:** 2026-12-01
- **Status:** accepted (blocker recorded; Coinche moved to Needs the Maintainer)

## Context

Coinche (La Coinche / La Belote Contrée) is a four-player partnership auction Belote. Its defining feature — the one the game is named after — is the **coinche**: a player may double the opponents' standing bid **out of turn** ("it is not necessary to wait for your turn to say coinche"), and the opponents may **surcoinche** (redouble) in reply. A coinche ends the bidding except for a surcoinche; a capot bid ends it and cannot be doubled. The catalogue entry is explicitly "Auction and doubling variants; distinguish them explicitly."

The DSL's auction mechanics are **turn-based**. `auction.ladder` (Skat) and `auction.rounds` (Pinochle) both advance seat by seat; every call is made by the seat whose turn it is. There is no out-of-turn / interrupt / "any player may act now" concept in either mechanic, and no auction in the repo or examples carries a turn-independent call. A coinche said by the player to the bidder's left (who is not yet on turn) cannot be represented.

A first draft that forced coinche to be said only on turn would change the game: the whole point of the coinche is that it can be sprung at any moment, ending the auction before the other two seats have spoken. That is a different game (the "Bridge-like" variant listed among Coinche's variations), not the catalogue-defined Coinche. Per the decision 0004/0005 precedent, a partial that omits the catalogue-defining feature is not "done."

## Decision

Record **Coinche** as **blocked** under Needs the Maintainer, in a new class: a game whose auction allows **out-of-turn** calls (coinche/surcoinche) cannot be expressed because the auction model is strictly turn-based. Do not commit a partial ruleset that turns the coinche into an on-turn call.

This is distinct from decisions 0004 (declarer post-bid card/suit choice) and 0005 (card-based team definition): 0006 is about the **timing** of an auction call, not its content or the team model. Coinche's numeric bid + trump-suit contract (e.g. "90 pique") *is* expressible via `auction.rounds` (each call can set both a number and a suit, as Pinochle's numeric bids do), and its scoring (dix de der, belote, capot, coinche multiplier) is expressible; the out-of-turn doubling is the first and independent blocker.

## Consequences

- The Coinche catalogue entry stays open until the auction model supports out-of-turn / interruptible calls — e.g. a mechanic where any seat may act on a standing bid before the turn advances, and a bid can be ended by such a call.
- The on-turn "Bridge-like" Coinche variant (coinche only in turn, does not end the auction) is a different profile and is not the catalogue entry; it would still need the numeric-bid + suit contract and the coinche multiplier, and is not implemented here.
- Other auction games that rely on out-of-turn calls (if any appear in later waves) are blocked the same way.
