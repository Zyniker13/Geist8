# 0019 — Écarté is blocked: the proposal exchange is a repeated, out-of-turn, conditional negotiation the DSL's exchange mechanics don't evidence

## Context

Écarté (catalogue: `docs/CATALOGUE.md:72`) is a two-player, five-trick game on the Piquet 32 deck (french-52 minus 2–6 per suit). Five cards each, one card turned to name the trump suit and set aside (it does not play). The cards rank K-Q-J-A-10-9-8-7 (the ace is low, below the jack). The non-dealer leads. The object is to win at least three of the five tricks. The catalogue names the game by its **proposal exchange** ("Proposal exchange and five tricks").

The proposal exchange (Roland Scheicher's rules, §8, the source the catalogue links) is a **repeated, out-of-turn, conditional negotiation** between the two players, before the first trick:

- The non-dealer has the first word. If he believes he can win three tricks with his hand, he plays to the first trick and names the suit.
- If he wants to improve his hand by exchanging, he says **"Je propose"** ("I propose"), which gives the dealer the same right.
- The dealer may **buy** (accept), **reject**, or **counter**. To buy, he asks "Combien?" ("How many?"); the non-dealer lays down a number of cards (or his whole hand) and draws that many from the stock (the talon). The dealer may then do the same.
- After the first exchange the non-dealer may propose again; the dealer may accept or reject again.
- The laying-down-and-taking (the "écarté") continues **until the non-dealer decides to play, or the dealer rejects a further exchange**. Play must begin at the latest when the stock is exhausted.
- The turned trump card may never be used to fill a hand.

So the exchange is not a single, fixed-point discard-and-draw: it is a **loop of out-of-turn proposals and buy/reject decisions** that only ends on a player's choice (the non-dealer plays) or the dealer's rejection, and it is **conditional** (it only happens if the non-dealer proposes; the number of cards exchanged is chosen by the player).

## Decision

Écarté is recorded as **blocked** under Needs the Maintainer. Three independent blockers:

1. **The proposal exchange is a repeated, out-of-turn, conditional negotiation.** The DSL's exchange mechanics (`exchange.kitty`, `exchange.discardTo`, `exchange.pass`) are discrete, single-shot phases at fixed points in the phase sequence, with a fixed `count` and a fixed `to`/`from` zone. None of them expresses a **loop** of **out-of-turn** proposals in which one seat proposes, the other seat chooses to buy or reject, and the loop repeats until a player decides to play or the dealer rejects. There is no buy/reject decision primitive, no "repeat until a seat chooses" loop, and no out-of-turn concept in the exchange mechanics (the same blocker class as Coinche's out-of-turn auction, decision 0006, and Schnapsen's player-initiated closing, decision 0016). This is the first and independent blocker, and it is the feature the catalogue names.
2. **The forced overtake (Stichzwang).** Scheicher §7: a player who cannot beat the highest card of the suit led must play a lower card of that suit if he can; if he cannot, he must trump; if he cannot, he may discard. This is a **dynamic, trick-state-dependent** play obligation (the legal plays change as the trick fills), the same blocker class as Tute's forced overtake (decision 0011) and Schnapsen's forced overtake (decision 0016). The DSL's trick-play mechanic has a static `follow.mustFollow` and `winner`/`strength`, but no `mustBeat`/overtrump constraint and no trick-state-dependent `playAllowed`.
3. **The trump-king declaration point and the special points (Sonderpunkte).** A player who holds the trump king and declares it before his first play scores a point immediately (Scheicher §5); and, when a game is played with **no** exchange, extra points are scored for winning tricks without having proposed / after a rejected proposal (Scheicher §10). These are order-dependent, conditional bonuses (a point awarded on a declaration before play, and points conditioned on whether an exchange happened) that the DSL's `score` mechanic (a final score computed at the end) and expression language (no ordering/sequence-of-events primitive) do not evidence — the same blocker class as Piquet's repique/pique (decision 0013).

## Consequences

- Écarté is not built in M4; it is listed under Needs the Maintainer in `STATUS.md`.
- A repeated, out-of-turn, conditional exchange mechanic (a proposal/buy/reject loop that ends on a player's choice or a rejection) would be needed, along with a dynamic trick-state-dependent play obligation (the forced overtake) and an order-dependent, conditional scoring primitive (the trump-king declaration point and the no-exchange special points).
- The Piquet 32 deck (french-52 minus 2–6 per suit), the five-card deal, the turned trump card (set aside, does not play), the K-Q-J-A-10-9-8-7 rank (ace low, via a `strength(c)` def with a custom rank list), the non-dealer lead, the five tricks, and the "win at least three of five" target are expressible; the proposal exchange, the forced overtake and the trump-king/special points are the blockers.
