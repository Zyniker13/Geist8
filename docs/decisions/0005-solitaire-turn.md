# 0005: solitaire.turn semantics

Date: 2026-12-04

## Context

The patience family (klondike, freecell, spider) shares one mechanic,
`solitaire.turn`. Implementing it raised four semantic questions the
schema leaves open, and one performance fault that showed up in the
move-generation profile.

## Decisions

1. **Def argument order.** A stacking def is called as
   `canStack(covering, moving)` — the card already on the pile first, the
   card being placed second — while a foundation def is called as
   `canFound(moving, covering)`, because the catalogue writes the two
   kinds differently ("one rank lower than the card it covers" vs "one
   rank higher than the card already there"). Calling with the card the
   rule text names first keeps the def algebra and the rule text aligned
   without rewriting catalogue data.
2. **Redeal resets the whole table.** When a deal cycle starts, every
   zone instance is cleared (by entry key, so columned zones whose owner
   is a column index, seat-scoped zones, and deal sources the ruleset
   does not declare all reset). The previous owner-range loop left
   columned zones uncleared, so a re-deal after a stuck patience game
   piled a fresh 52 cards on top of the old layout (52 became 91).
3. **A stuck position is a loss.** The phase ends when the ruleset's
   continuous end condition fires (checked after every move) *or* when no
   legal move exists. Without the second clause the engine's turn loop
   would spin forever on a dead position. The engine then scores the
   deal and re-deals, exactly as it does after any completed deal.
4. **Spider run moves are one move per suffix.** A same-suit descending
   run of length k offers k moves (each a flat card list), not one move
   carrying a nested list of candidate segments. The applier removes the
   segment and turns the newly exposed card face up, as KL-3.1/SP-2.1
   require.
5. **Finishing under a policy, not under uniform random.** Uniform
   random play never finishes the shared-pile patience games (freecell
   sat at foundation 0 through 20,000 moves; the free-cell shuffle is
   reversible so the state space cycles). The reference policy is
   deterministic-greedy with an anti-reversal guard and a seeded
   tiebreak. Finish rates under that policy are reported per game;
   anything short of 100/100 goes to `docs/SUPPORT.md` under the spades
   precedent. Seat-scoped patience differs: russian bank finishes 100/100
   under plain random play because stop is always available, and
   spite-and-malice cycles forever (single tableau pile; see SUPPORT.md).
6. **Parse cache.** Def bodies re-parse on every call (`canStack` runs
   per candidate move), which dominated move generation. `expr.parse`
   now memoises by source text (bounded at 4096 entries; parse trees are
   pure functions of their source).
7. **Seat-scoped patience rotation.** `patience.turn` keeps the acting
   seat in `mech.pat_turn` and advances it after every move (pass
   included). A stopped seat still gets its turns but only pass moves,
   so `mech.pat_passes` counts consecutive passes; once it reaches the
   seat count the phase is over and the engine ranks by the end
   `rank` list (multi-criteria, e.g. foundation then tableau).

## Consequences

The playtester (M3) needs the policy notion per family: "always play a
legal move" is not enough for patience games. The parse cache is global
and text-keyed; it stays correct because expression sources are
immutable data.
