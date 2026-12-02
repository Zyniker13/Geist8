# 0032 — Snap is blocked: the base form is real-time slapping (a timing/race mechanic) not expressible in the DSL

## Context

Snap (catalogue: `docs/CATALOGUE.md:87`) is a **war / slapping** game on the **French 52** deck (2–8 players, best 4), with the catalogue note **"Optional turn-based accessible mode labeled a variant."**

The standard game (Wikipedia, `Snap (card game)`):

- **Deck.** The full **French 52-card pack**, dealt out evenly (the catalogue's 2–8 range is the social range; the deck divides evenly only for 2 and 4 players, so the standard playable range is 2–4).
- **Turn.** Each player in turn turns over the top card of their pile face up onto a shared pile.
- **Slapping.** When two consecutive cards on the pile are of the **same rank**, any player may **slap** the pile (or shout "snap") to claim it. The player who slaps first takes the whole pile and adds it to the bottom of their own pile.
- **Penalty.** A player who slaps when the top two cards do **not** match loses one of their cards (a penalty card) to the pile.
- **End.** The game ends when one player has no cards left; the other player(s) win.

## Decision

Snap is recorded as **blocked** under Needs the Maintainer. One decisive blocker:

1. **The base form is a real-time slapping race, which is not expressible in the DSL.** The defining mechanic is a **simultaneous, timing-based race**: every player watches the shared pile and the first to react (slap / shout) wins it. The DSL is a **turn-based, deterministic** description language: its mechanics (`deal`, `*.turn`, `*.round`, `score`) model one seat acting at a time with a well-defined legal-action set. There is no **simultaneous reaction / first-to-act** primitive, no **timing conflict resolution**, and no **penalty for a false call** (slapping on a non-match). This is the **same blocker class as Egyptian Ratscrew** (catalogue note "Timing conflict resolution needs dedicated mechanic; out of scope for now") and **Spit / Speed** (catalogue note "timing mechanic deferred for accessibility review").

The catalogue note **"Optional turn-based accessible mode labeled a variant"** confirms the catalogue's own intent: the **turn-based accessible mode is a variant**, not the base. A turn-based Snap (each seat in turn declares a match or passes, with a false-call penalty) would be expressible, but it is a **variant** and belongs to **M6 (Variants and house rules)**, not the M5 base build.

## Consequences

- Snap (base, real-time slapping) is not built in M5; it is listed under Needs the Maintainer in `STATUS.md`.
- A **turn-based accessible Snap variant** (deterministic, false-call penalty) is a candidate for **M6** once the base-form timing mechanic is out of scope.
- The deck (French 52) and the pile/take-all structure are expressible; only the real-time race and false-call penalty are the blocker.
