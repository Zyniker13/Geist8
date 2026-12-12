# 0033 — Egyptian Ratscrew is blocked: the base form is a real-time slapping race (timing conflict resolution) not expressible in the DSL

## Context

Egyptian Ratscrew (catalogue: `docs/CATALOGUE.md:88`) is a **war / slapping** game on the **French 52** deck (2–8 players, best 4), with the catalogue note **"Timing conflict resolution needs dedicated mechanic; out of scope for now."**

The standard game (Wikipedia, `Egyptian ratscrew`):

- **Deck.** The full **French 52-card pack**, dealt out evenly (the catalogue's 2–8 range is the social range; the deck divides evenly only for 2 and 4 players, so the standard playable range is 2–4).
- **Turn.** Each player in turn turns over the top card of their pile face up onto a shared pile.
- **Slapping.** A set of **forbidden combinations** is agreed in advance (e.g. two 7s, a 7 of clubs, a face card, two cards of the same rank, etc.). When the top of the shared pile forms a forbidden combination, any player may **slap** the table to claim the pile. The player who slaps first takes the whole pile and adds it to the bottom of their own pile.
- **Penalty.** A player who slaps when the top of the pile does **not** form a forbidden combination loses one of their cards (a penalty card) to the pile.
- **End.** The game ends when one player has no cards left; the other player(s) win.

## Decision

Egyptian Ratscrew is recorded as **blocked** under Needs the Maintainer. One decisive blocker:

1. **The base form is a real-time slapping race, which is not expressible in the DSL.** The defining mechanic is a **simultaneous, timing-based race**: every player watches the shared pile and the first to react (slap) wins it. The DSL is a **turn-based, deterministic** description language: its mechanics (`deal`, `*.turn`, `*.round`, `score`) model one seat acting at a time with a well-defined legal-action set. There is no **simultaneous reaction / first-to-act** primitive, no **timing conflict resolution**, and no **penalty for a false call** (slapping on a non-forbidden combination). The catalogue note itself states this: **"Timing conflict resolution needs dedicated mechanic; out of scope for now."** This is the **same blocker class as Snap** (decision 0032) and **Spit / Speed** (catalogue note "timing mechanic deferred for accessibility review").

The forbidden-combination set is a **configurable option** (the players agree it before the game), which would be expressible as an `options` declaration, but the real-time race and false-call penalty are the blocker.

## Consequences

- Egyptian Ratscrew (base, real-time slapping) is not built in M5; it is listed under Needs the Maintainer in `STATUS.md`.
- A **turn-based accessible variant** (deterministic, false-call penalty, configurable forbidden-combination set) is a candidate for **M6** once the base-form timing mechanic is out of scope.
- The deck (French 52), the pile/take-all structure, and the configurable forbidden-combination option are expressible; only the real-time race and false-call penalty are the blocker.
