# 0008 — Schieber Jass is blocked: the "push" is a two-seat contract negotiation the auction model cannot express

- **Date:** 2026-12-01
- **Status:** accepted (blocker recorded; Schieber Jass moved to Needs the Maintainer)

## Context

Schieber Jass (Swiss Jass) is a four-player partnership point-trick game, played with the 36-card Jass pack (substitutable by the French 36: french-52 minus 2–5, the same deck Durak uses). Its defining feature — the one the game is named after — is the **push** (*schieben*): after the deal, **forehand proposes a contract, and forehand's partner must then choose the final contract**. The two partners negotiate the contract between themselves; the opponents never bid. Possible contracts are the four suits (single/double scoring), *Obenabe* (no trumps, treble) and *Undenufe* (no trumps, inverted suit order, quadruple). The single/double/treble/quadruple factor multiplies all hand scoring (tricks, Weis, Stöck).

The DSL's auction mechanics are **turn-based and seat-cycling**. `auction.ladder` (Skat) and `auction.rounds` (Pinochle) both advance seat by seat from `firstBidder` around the table; every call is made by the seat whose turn it is, and a round ends on a condition such as `firstToAccept`, `threeHavePassed` or `allSeatsHaveBid`. There is no way to restrict a round to **two specific seats**, and no way to make the **partner** (the seat two places away, not the next seat) the second bidder. The push is exactly such a two-seat, non-adjacent negotiation: forehand speaks, then forehand's partner speaks, and the opponents are skipped.

A first draft that made the contract a single-seat call by forehand (no partner choice) would change the game: the partner's ability to redirect the contract is the whole point of the push, and it is the catalogue entry's named feature ("Trump, obenabe, undenufe; push; declarations optional"). Per the decision 0004/0005/0006/0007 precedent, a partial that omits the catalogue-defining feature is not "done."

## Decision

Record **Schieber Jass** as **blocked** under Needs the Maintainer, in the same class as decision 0006 (Coinche): a game whose auction is a **restricted-seat / non-turn-order negotiation** (forehand proposes, partner finalizes) cannot be expressed because the auction model is strictly a turn-order cycle over all seats. Do not commit a partial ruleset that drops the partner's contract choice.

This is distinct from the other blockers: 0004 (declarer post-bid card/suit choice), 0005 (card-based team definition), 0006 (out-of-turn calls), 0007 (trick-level combination detection). 0008 is about **who may act in the auction and in what order** — the auction must be restricted to the two partners, with the partner (a non-adjacent seat) acting second. Schieber Jass's deck (French 36), non-natural trump rank (Under > 9 > Ace > King > Ober > Banner, via a `strength(c)` def as in Skat), the Jass trumping rule (may trump even when able to follow suit), the +5 last trick and +100 match bonus, and the single/double/treble/quadruple multiplier **are** expressible; the two-seat push is the first and independent blocker.

## Consequences

- The Schieber Jass catalogue entry stays open until the auction model supports a **two-seat / partner-restricted** round — e.g. a mechanic where a named pair of seats (the partners) negotiate a contract and the opponents are skipped, or where the second bidder is the partner rather than the next seat.
- The Weis and Stöck declarations are listed as optional in the catalogue and are not the blocker; they would additionally need a declaration mechanic (a player announcing a held combination for points), which is a separate gap.
- Other partnership games whose contract is negotiated between the two partners (if any appear in later waves) are blocked the same way.
