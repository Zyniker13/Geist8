# 0004: Document beggar-my-neighbor as unfinishable, propose a stall clause

**Date:** 2026-12-03

## Context

Family 4 adds pile-reveal mechanics. beggar-my-neighbor (`beggar.turn`) is
straightforward to implement (BMN-3.1/3.2/3.3), but the catalogue's ruleset
cannot finish: the deal gives 5 cards per seat (4 players) and a 32-card
stock, and only BMN-3.2 draws from the stock — one card per rank match. If a
full lap passes with no match, every hand empties while the stock stays full.
No seat can act; `end.when: stockCount() == 0` is unreachable. Measured:
0/10 finishes at 4 and 6 players, 3/10 at 8.

The real game deals the whole deck (13 cards per seat) and has no stock.

## Decision

1. Implement `beggar.turn` faithfully to BMN-3.x and record the dead state
   in `docs/SUPPORT.md` rather than inventing behavior the ruleset does not
   state (a forced redeal, discarding the stock, or dealing the whole deck
   would all contradict BMN-1.1).
2. Keep the war-side stall guard (empty hands + pending payments) separate:
   there the ruleset's WR-4.1 says a player with no cards loses, so ending
   the deal is what the ruleset itself states.
3. Propose (schema-extension milestone) an `end.stall` clause: conditions
   under which a deal ends despite the stated `end.when` never evaluating
   true, with an explicit resolution rule.

## Consequences

- beggar-my-neighbor appears in `docs/SUPPORT.md` like spades (decision 0002).
- The stall-guard special case in war remains rule-driven (WR-4.1), not a
  general engine behavior.
- A future `end.stall` extension would let the catalogue's own beggar deal
  terminate deterministically without touching the ruleset.
