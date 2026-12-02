# 0026 — Ninety-Nine (Adding Game) is blocked: the running pile total is non-monotonic and player-chosen, which the DSL's count-play mechanic doesn't evidence

## Context

Ninety-Nine (catalogue: `docs/CATALOGUE.md`, "Ninety-Nine (Adding Game)") is an **adding** game on the **French 52** deck (2–6 players, best 4), with the catalogue note **"Cards adjust the running total; distinguish from trick game."** It is the adding game of the same name — a drinking game whose object is to keep the face-up pile's total at or under 99 — and is explicitly *not* the exact-bid trick game of the same name (decision 0025).

- **Deal and objective.** Each player starts with **5 pennies (chips)**. The dealer deals **3 cards** to each player from a standard 52-card pack (more than 4 players use two decks and start with 3 pennies); the undealt cards form a face-down **stock**. The player to the dealer's left starts and the turn passes **clockwise**.
- **A turn.** A player plays **one of their three cards** face-up to the centre pile, **calls out the new total value** of the face-up pile, then **draws the top card of the stock** (the hand size stays 3). When the pile is empty the count is zero; each card played adds its pip value to the total, with **jacks and queens counting as 10**.
- **Special cards.** The total is adjusted, not merely added to:
  - **Ace** — increases the total by **1 or 11, at the player's choice**.
  - **Four** — the total **stays the same** but the **direction of play reverses**.
  - **Nine** — counts as **zero**: the total stays the same and play passes to the next player in turn.
  - **Ten** — **increases or reduces** the total by **10, at the player's choice**.
  - **King** — the total is **set to 99**.
- **Over 99.** If a player **cannot play without taking the total over 99**, they **lay down their hand** and the play ends; they **toss one penny** into the centre, and a player with no pennies left **drops out of the game**. After each hand the deal passes to the next player still in, and hands continue **until only one player has any pennies left** — that player wins.
- **Stock exhaustion.** When the stock runs out, the top card of the discard pile is set aside to start a new discard pile (the count is unchanged) and the rest is shuffled into a new stock so play can continue.

## Decision

Ninety-Nine (Adding Game) is recorded as **blocked** under Needs the Maintainer. One decisive blocker:

1. **The running pile total is non-monotonic and player-chosen, which the DSL's `count-play` mechanic doesn't evidence.** The total is not a deterministic sum of per-card values: the **Ten can reduce** it by 10 (or increase it, the player's choice), the **King sets** it to 99 (a jump, not an add), the **Ace** is +1 or +11 and the **Ten** is +10 or −10 **at the player's choice**, and the **Nine** and **Four** leave it unchanged. The only running-total mechanic in the repo or examples is **cribbage's `count-play`**, whose `valueOf` is a **deterministic per-card expression** (ace 1, court 10, else the pip value) and whose total is the **monotonic sum** of those values over the played sequence, with a hard `limit` and a `go` (can't-play) condition. There is no idiom for a **per-turn, player-chosen sign or magnitude** on a card's contribution, a **"set the total to X"** operation, or a **total that can decrease** — the `count-play` total only ever increases. The same blocker class as Tressette's fractional scoring (decision 0017, a total the integer-only, additive DSL can't compute) and Piquet's order-dependent repique/pique (decision 0013, a total that depends on the order and timing of events).

Two further independent blockers:

2. **The direction reversal (the Four).** The Four leaves the total unchanged but **reverses the direction of play** (clockwise ↔ counter-clockwise) until another Four is played. The `count-play` mechanic has a **fixed `firstPlayer` and a fixed turn sequence** (cribbage alternates the two seats); there is no **reverse-direction** concept and no way to make the turn order depend on the running play state.
3. **The per-seat elimination and coin economy.** A player who cannot play **lays down their hand and loses a penny**, and a player with no pennies **drops out**, so the active seat set **shrinks mid-hand** and the hand continues with the survivors; the **match** runs over repeated hands until one player holds all the pennies. The `count-play` `go` condition is a **two-player "say go, the opponent continues"** — not a **multi-seat elimination with a per-seat coin counter and a multi-hand match** that ends when one seat holds all the coins.

The rest is expressible, so the blockers are isolated to the total, the direction, and the elimination:

- **The deck, deal, and stock** are expressible: the **French 52** deck, a **3-card deal** to each seat, and a face-down **stock** with a **draw-to-replenish** after each play (the hand size stays 3) — the same pattern as the cribbage deal and the fishing games' stock.
- **The pip values** (2–8 face, 9 zero, 10 and court 10) are expressible as a `valueOf`-style `def` over the card's rank, the same pattern as cribbage's `valueOf`.
- **The "cannot play without going over 99" test** is expressible as a per-turn predicate over the current total and the candidate card, the same pattern as cribbage's `go` (can't play without passing the limit).
- **The stock-exhaustion reshuffle** (set the top discard aside, shuffle the rest into a new stock, count unchanged) is expressible as a stock/discard management effect, the same pattern as the fishing games' stock handling.
- **The "last player with pennies wins" match structure** is expressible as a `match`-scope per-seat coin counter with a match-scope end check, the same pattern as the multi-hand match games.

The 2-deck / 3-penny form for more than 4 players and the named variants (interchanged Nine/King, interchanged Four/Nine, Ten-always-reduces, Ace-as-1-or-11, the two-player Four-repeats rule, the 1950s Daniel Stack version) are variants deferred to M6 as separate files (decision 0002), not a blocker on the standard game.

## Consequences

- Ninety-Nine (Adding Game) is not built in M5; it is listed under Needs the Maintainer in `STATUS.md`.
- A way to express a **non-monotonic, player-chosen running total** — where a card's contribution can be a player-chosen sign or magnitude, the total can be **set to a fixed value** rather than only added to, and the total can **decrease** — would be needed, along with a **direction-reversal** turn-order concept and a **multi-seat elimination with a per-seat coin economy** across a multi-hand match. The deck, deal, stock, pip values, the over-99 test, the stock reshuffle, and the match structure are expressible once those exist. The 2-deck form and the named variants would then be separate M6 files.
