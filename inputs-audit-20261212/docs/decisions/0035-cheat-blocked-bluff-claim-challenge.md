# 0035 — Cheat (I Doubt It) is blocked: the base form is a bluff/claim-and-challenge loop (claim, contest, reveal, penalty) not expressible in the DSL

## Context

Cheat / I Doubt It (catalogue: `docs/CATALOGUE.md:94`) is a **beating / bluffing** game on the **French 52** deck (3–8 players, best 4), with the catalogue note **"Challenges and bluff statements."**

The standard game (Pagat, `cheat.html`):

- **Deck.** The full **French 52-card pack** (jokers optional), dealt out evenly to the players.
- **Turn.** In turn, a player lays down **one to three cards face down** and makes a **claim** about what they are (e.g. "three 7s", "two aces", "a 10 and a 9").
- **Challenge.** The next player (or any player, by house rule) may **contest** the claim by calling **"I doubt it" / "cheat"**.
- **Resolution.** The laid-down cards are **revealed**. If the claim was **correct**, the challenger is penalized (takes the cards, or the claimant does, by version); if the claim was **false**, the claimant is penalized. The penalty cards are added to the offending player's hand.
- **End.** The **first player to get rid of all their cards** wins.

## Decision

Cheat is recorded as **blocked** under Needs the Maintainer. One decisive blocker:

1. **The base form is a bluff / claim-and-challenge loop, which is not expressible in the DSL.** The defining mechanic is a **claim → contest → reveal → penalty** cycle: a player makes a **statement** about face-down cards, another player may **contest** that statement, the cards are **revealed**, and the **wrong party is penalized** based on whether the statement was true. The DSL is a **turn-based, deterministic** description language whose mechanics (`deal`, `*.turn`, `*.round`, `score`) model one seat acting at a time with a well-defined legal-action set and a **fixed, verifiable** legality check. It has no primitive for a **player-authored claim** (a free statement about hidden cards), no **contest / challenge** action that another seat takes against that claim, and no **reveal-and-penalty resolution** that branches on whether a claim was true. The catalogue note itself names the mechanic: **"Challenges and bluff statements."**

This is a **different blocker class** from the real-time races (Snap 0032, Egyptian Ratscrew 0033, Spit / Speed 0034): those are blocked on **timing / simultaneous play**, whereas Cheat is blocked on **bluffing with contest resolution**. Both are out of scope for the current DSL.

The deck (French 52), the face-down lay-down, and the first-to-empty-the-hand end condition are expressible; only the claim/contest/reveal/penalty loop is the blocker.

## Consequences

- Cheat (base, bluff / claim-and-challenge) is not built in M5; it is listed under Needs the Maintainer in `STATUS.md`.
- A **deterministic variant** (e.g. a fixed claim set with no free statements, or a no-challenge "rummy-style" shedding) would be expressible but is a **variant** and belongs to **M6 (Variants and house rules)**, not the M5 base build.
- The deck, the face-down lay-down, and the end condition are expressible; only the claim/contest/reveal/penalty loop is the blocker.
