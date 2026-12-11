# 0054 — Michigan / Tripoli: the three-part session wrapper is a top-level engine change, scoped but not built

## Context

Michigan / Tripoli (catalogue 0037) is blocked by its catalogue-defining feature:
the **three-part session** — a session made of three distinct games played back to
back, each with its own deal and stop set, whose overall result is the combined
result of all three parts (`inputs/docs/decisions/0037-michigan-tripoli-blocked-three-part-session.md`).
A ruleset describes one game (a single `setup`, a sequence of `phases`, one `end`),
so the wrapper is not expressible. Proposal 0037 (`docs/proposals/0037-multi-game-session-wrapper.md`)
records the `session` idiom; the ROADMAP's 2026-12-08 decision approves building it.

## Finding (scope assessment)

The `session` wrapper is a **top-level structural change**, not a mechanic:

- the loader (`parlorlab/load.py`) requires a fixed top-level key set
  (`id, game, version, phases, zones, players, deck, orders, options, vars, defs,
  setup, end`); a session document composes N such games, so the loader needs a
  `session` branch that validates N child game docs;
- the engine (`parlorlab/engine.py`, 730 lines) runs one game's deal cycle
  (`_start_deal_cycle` / `_after_cycle` / `deal_index`); a session must run each
  child game to its own end, carry each part's result, and resolve the overall
  winner from the combination — a new top-level game loop above the deal cycle;
- the schema (`schema/proposed/`) needs a `session` document shape.

Each individual stops part IS expressible (the deck is French 52; the parts are
stops games in the style of Russian Bank / Spite and Malice), but the wrapper is
the blocker, and it is a large, cross-cutting engine change (loader + engine loop
+ schema), not a contained mechanic like the roem / push / complement / run-of-N
primitives this milestone added.

## Decision

Michigan stays blocked on the three-part session wrapper. The scope is recorded
here so a future build is a contained task: a `session` loader branch, a
session-level game loop that runs N child games and combines their results, and a
schema delta. Do not commit a partial that drops the three-part structure (the
catalogue's named feature).

## Consequences

- Michigan / Tripoli stays under Needs the Maintainer until the session wrapper
  lands.
- The wrapper is the last M16 blocker in the ROADMAP's list; the other M16
  mechanics shipped this milestone (Klaverjassen roem, Schieber Jass push, Escoba
  complement, Chinchón run-of-seven) or are recorded with their genuine remaining
  blocker (Brisca arrastre, Piquet repique/pique, Bezique meld-reuse, Écarté
  proposal exchange).