# 0034 — Spit / Speed is blocked: the base form is a real-time race (simultaneous play, first to empty the hand) not expressible in the DSL

## Context

Spit / Speed (catalogue: `docs/CATALOGUE.md:93`) is a **real-time patience** game on the **French 52** deck (2 players for Spit, 4 for Speed), with the catalogue note **"Distinct rulesets; timing mechanic deferred for accessibility review."**

The standard game (Pagat, `spit.html`):

- **Deck.** The full **French 52-card pack** (one deck for Spit, two for Speed).
- **Deal.** Each player receives a small face-down hand (5 for Spit, 4 for Speed); the remainder forms a shared stock. Two "spit" piles start empty in the center.
- **Play.** A player turns the top card of the stock face up onto one of the two spit piles, or plays a card from their hand onto a spit pile if it is one rank higher or lower than the top of that pile (any suit), drawing a replacement to keep their hand size. The defining feature is that **both players act in real time, racing to empty their hand** — play is not a strict alternating turn.
- **End.** The **first player to empty their hand** wins.

## Decision

Spit / Speed is recorded as **blocked** under Needs the Maintainer. One decisive blocker:

1. **The base form is a real-time race, which is not expressible in the DSL.** The defining mechanic is a **simultaneous, timing-based race**: every player plays as fast as they can and the first to clear their hand wins. The DSL is a **turn-based, deterministic** description language: its mechanics (`deal`, `*.turn`, `*.round`, `score`) model one seat acting at a time with a well-defined legal-action set. There is no **simultaneous reaction / first-to-act** primitive and no **timing conflict resolution** for who plays first. The catalogue note itself states this: **"timing mechanic deferred for accessibility review."** This is the **same blocker class as Snap** (decision 0032) and **Egyptian Ratscrew** (decision 0033).

The deck (French 52), the hand/stock/spit-pile structure, the one-rank-above-or-below placement rule, and the first-to-empty-the-hand end condition are all expressible; only the real-time simultaneous play is the blocker.

## Consequences

- Spit / Speed (base, real-time race) is not built in M5; it is listed under Needs the Maintainer in `STATUS.md`.
- A **turn-based accessible variant** (strict alternating turns, first to empty the hand wins) is a candidate for **M6** once the base-form timing mechanic is out of scope.
- The deck, the hand/stock/spit-pile structure, the placement rule, and the end condition are expressible; only the real-time race is the blocker.
