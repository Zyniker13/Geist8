# 0039 — Truco is blocked: the base form is a betting / raising loop with bluffs (call, raise, "truco" to double stakes), not expressible in the DSL

## Context

Truco (catalogue: `docs/CATALOGUE.md:116`) is a **trick / bluff** game on the **Spanish 40** deck (2–6 players, best 4), with the catalogue note **"Argentine profile first; Uruguayan and Brazilian separate profiles; optional declared signals."**

Truco (Pagat, `put/truco_ar.html`) is a **bluffing betting** game:

- **Deal.** Each player is dealt **three cards** (Spanish 40, 7 > 6 > 5 > 4 > 3 > 2 > 1, with the **7 of copas (spades)** the highest).
- **Lead.** In turn, a player **leads** a card to the table.
- **Betting loop.** The next player may **call** (accept the bet), **raise** (raise the bet), or call **"truco"** (double the stakes). The betting continues around the table — each player may call, raise, or "truco" — until someone **calls at the highest level**.
- **Trick.** Once the bet is settled, the remaining two cards are played (one at a time, with the same call/raise/"truco" option on each), and the **highest card wins the trick** and the pot.
- **End.** The first player to reach the target score wins.

## Decision

Truco is recorded as **blocked** under Needs the Maintainer. One decisive blocker:

1. **The base form is a betting / raising loop with bluffs, which is not expressible in the DSL.** The defining mechanic is a **call → raise → "truco" (double stakes)** betting cycle: a player leads a card, the others may **call, raise, or double the stakes**, and the loop continues until the bet is settled, after which the trick is played and the **highest card wins the pot**. The DSL is a **turn-based, deterministic** description language whose mechanics (`deal`, `*.turn`, `*.round`, `score`) model one seat acting at a time with a well-defined legal-action set and a **fixed, verifiable** legality check. It has no primitive for a **betting / raising loop** (a player's bet that others may call, raise, or double), no **stake / pot** that grows with each "truco", and no **bluff** (a player betting on a hand they do not intend to win). The catalogue note names the mechanic: **"Trick / Bluff."**

This is the **same blocker class** as **Cheat / I Doubt It** (decision 0035, bluff / claim-and-challenge loop): both are **bluffing** games whose defining mechanic is a **player-authored statement or bet that others may contest**, with resolution that branches on whether the statement/bet was justified. The DSL has no bluffing primitive.

The deck (Spanish 40), the three-card deal, the lead, and the highest-card-wins-the-trick resolution are expressible; only the **betting / raising / "truco" loop** is the blocker.

## Consequences

- Truco (base, betting / raising / bluff) is not built in M5; it is listed under Needs the Maintainer in `STATUS.md`.
- A **no-betting** variant (e.g. a fixed-stakes "play the highest card" shedding game with no call/raise/"truco") would be expressible but is a **variant** and belongs to **M6 (Variants and house rules)**, not the M5 base build.
- The deck, the deal, the lead, and the trick resolution are expressible; only the betting / raising / "truco" loop is the blocker.
