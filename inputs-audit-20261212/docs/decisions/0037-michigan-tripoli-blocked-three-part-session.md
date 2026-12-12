# 0037 — Michigan / Tripoli is blocked: the base form is a three-part session (three distinct games in sequence), not expressible in the single-game DSL

## Context

Michigan / Tripoli (catalogue: `docs/CATALOGUE.md:96`) is a **stops / layout** game on the **French 52** deck (3–8 players, best 4), with the catalogue note **"Three-part session; original assets, no branded board reproduction."**

Michigan / Tripoli (Pagat, `stops/3in1.html`) is a **three-in-one** stops game: a single session is made up of **three distinct games** played back to back, each with its own deal pattern and stop combinations, and the **overall winner** is determined by the **combined result** of all three parts. The catalogue note names the structure directly: **"Three-part session."**

## Decision

Michigan / Tripoli is recorded as **blocked** under Needs the Maintainer. One decisive blocker:

1. **The base form is a three-part session, which is not expressible in the DSL.** A ruleset in this DSL describes **one game**: a single `setup`, a sequence of `phases`, and one `end` condition that resolves a single winner. There is no primitive for a **session of multiple distinct games** played in sequence, each with its own deal and stop set, whose **overall result** is the combination of the three parts. The catalogue note is explicit: **"Three-part session."** The individual parts are stops games (expressible, in the style of **Russian Bank** 0030 and **Spite and Malice** 0031), but the **three-part session wrapper** — playing all three and combining their results — is not.

This is a **different blocker class** from the real-time races (0032–0034) and the bluff loop (0035): Michigan / Tripoli is blocked on **multi-game session structure**, not timing or bluffing.

The deck (French 52) and each individual stops part are expressible; only the **three-part session** is the blocker.

## Consequences

- Michigan / Tripoli (base, three-part session) is not built in M5; it is listed under Needs the Maintainer in `STATUS.md`.
- A **single-part** stops game (one of the three, played on its own) would be expressible but is a **variant** and belongs to **M6 (Variants and house rules)**, not the M5 base build.
- The deck and each individual stops part are expressible; only the three-part session wrapper is the blocker.
