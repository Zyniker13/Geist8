# Decision 0003 — M2 family 4 (patience / rest) mechanic plan

## Context

M2's last family groups eleven remaining catalogue rulesets whose play
mechanics do not fit trick-taking, shedding, or capture. A survey of
`inputs/rulesets/*.ruleset.json` shows four distinct mechanics:

- `war.round` — war, beggar-my-neighbor. Simultaneous or forced reveals
  with pile capture; action caps bound the game.
- `memory.turn` — concentration. Flip two face-up from a grid, matching
  ranks are taken, non-matches flip back and pass the turn.
- `layout.turn` — sevens; `draw.turn` — golf. Hand-to-shared-layout or
  draw-and-swap turns with pass/knock rules (the passing mechanic from
  family 2 already covers old-maid-style turn flow; these add a shared
  layout and a draw-or-discard step).
- `beating.turn` — durak. Attack/defend with throw-ins, table clears,
  role swap, and a loser-take penalty.
- `solitaire.turn` / `patience.turn` — klondike, spider, freecell,
  russian-bank, spite-and-malice. Column-movement solitaire over shared
  tableau/foundation zones with `canStack` / `foundationNext` /
  `canFound` legality rules; end `when: foundations().count() == N`
  (klondike) or equivalent.

## Decision

1. Implement family 4 as four small mechanics in this order: first
   `war.round` + `memory.turn` (simplest, self-contained), then
   `beating.turn` and `layout.turn`/`draw.turn` (share the existing
   passing-turn infrastructure), then `solitaire.turn`/`patience.turn`
   as one shared engine over zone stacks.
2. A solitaire ruleset with no `endDealWhen`/`finishWhen` ends per its
   `end.when` only; the engine's continuous end-check handles that.
3. Solitaire games that cannot finish under first-legal-move play (a
   known property of klondike with a one-card pass) get 100 seeded
   games like everything else; any ruleset that stalls without a rule
   cause is documented in `docs/SUPPORT.md` rather than fudged.

## Consequences

- New engine modules stay under ~400 lines each: `war.py`, `memory.py`,
  `beating.py`, `solitaire.py`; `layout.turn`/`draw.turn` extend the
  existing passing/turn machinery instead of a new file.
- Each ruleset gets its 100-seed e2e test plus exact replay; the
  family lands as several small commits (one per mechanic), each green.
