# 0005 — Card-based partnerships (hidden teams)

**Status:** proposal for M5. Unblocks decisions 0005 and 0018 (Sheepshead,
Doppelkopf, Klabberjass) — the three catalogue records whose first and
independent blocker is a partnership defined by card holding rather than by
seat.

## Problem

The team model is seat-based. `players.teams` is a static string (`none` or
`partnershipOpposite`), and the context functions `team(s)`, `partner(s)` and
`opponents(s)` derive a seat's team from that static spec: team = seat mod
num_teams, partner = seat + half the table. Three games define their
partnership by *which cards players hold* instead:

- **Doppelkopf:** the two players holding the queens of clubs are partners
  against the other two (decision 0005). The partnership is hidden until the
  queens are played.
- **Sheepshead:** the picker's partner is the holder of a designated card —
  the jack of diamonds, or a called ace of a fail suit (decision 0005).
  Hidden until that card is played.
- **Klabberjass:** cards are dealt face up one at a time until two aces have
  appeared; the two players who received them are partners (decision 0018).

Every part of the engine reads teams through `team(seat)`: trick scoring
(`tricks_won` keyed by team), the `taken` pile's `toTeam`, `partner()`,
`opponents()`, score phases and the end check. With a static spec none of
these can express a partnership that depends on the dealt hands — decision
0005 records that a draft using `team(holderOf('QC'))` faults at runtime
because `team()` cannot return a card-dependent value.

Everything else these three games need per-deal is already expressible: the
32-card pack (`deck.remove` of 2–6, as skat does), face-up deal packets and
`turnOver` (briscola's trump card, euchre's `then` effects), the blind swap
(`exchange.kitty`), pick-up auctions (`auction.rounds` calls that set vars),
and per-seat point accumulation (`onTrickEnd` effects, skat's shape).

## The smallest change

One new value for the existing `players.teams` string, and three context
functions that consult a per-seat team table when the ruleset names it:

```jsonc
"players": {
  "counts": [4],
  "default": 4,
  "teams": "assigned"      // new mode; "none" and "partnershipOpposite" unchanged
}
```

1. **`players.teams: "assigned"`** creates two teams and no static mapping.
   The ruleset declares a seat-scoped integer var (e.g. `seat.team`) and
   writes it with ordinary effects — `set seat.team[s] to contains(hand(s),
   'QC') ? 1 : 0` in a phase's `before`, in `deal.then`, or in
   `onTrickEnd`. No new effect verb, no new mechanic: the assignment is
   rules text, visible in the ruleset, in the same effect language every
   other rule uses. A var named `team` (seat scope) is the default the
   functions consult; any other seat-scoped var can be marked with
   `"assigns": true` on its declaration.
2. **`team(s)`** returns that var's value for `s` when the ruleset uses
   `teams: "assigned"` (falling back to `s % 2` before assignment or when
   the var is unset). `partner(s)` and `opponents(s)` follow from it:
   `partner` returns the other seat mapped to the same value, `opponents`
   the rest. When no var is declared, all three behave exactly as today, so
   no existing ruleset changes.
3. **`numTeams: 2`** on `players` is accepted by the loader next to
   `teams: "none"`-style specs so a ruleset can state the count it assigns
   (Sheepshead's five-player table has three parties; the loader today
   derives `num_teams` only from the static string).

That is the whole schema delta. It rides entirely on machinery that exists:
seat-scoped vars are first-class (`seatDeal`/`seatMatch`, indexed writes via
`set seat.x[s] to …`), `holderOf(card)` and `contains(hand(s), 'QC')` are
catalogue builtins, and trick scoring already routes team attribution
through the same `team()` function (`_team_of_seat`), so an assigned map
flows into `tricks_won` without touching the trick mechanic.

### Engine notes

- `load.new_state` treats `teams: "assigned"` as two teams (or the given
  `numTeams`), and does not seed any mapping.
- `context.build_ctx`'s `team`/`partner`/`opponents` functions read the
  assigned var first when the ruleset opts in; `teams()` still lists team
  indexes.
- The hidden-teams property is preserved by construction: nothing exposes
  the var beyond what zone visibility already hides, and the naive players
  do not read opponents' hands anyway. Whether the *engine* reveals hidden
  information to a UI is outside the interpreter's concern (seats already
  have face-down hands).

### The checker delta

None. The snapshot checker never validates the `teams` string (only
`counts`/`default`), the var the ruleset declares is an ordinary
`seatMatch` declaration, and no new deck or id grammar appears. Until the
snapshot is updated, `scripts/check_proposed.py` keeps running it read-only;
the M5 rulesets validate against the proposed schema with the existing
harness unchanged.

## Scope and what stays out

- **Unblocked by this mechanic alone:** Doppelkopf and Klabberjass's
  partnerships. Their rulesets land under `proposed-rulesets/0005/` —
  Doppelkopf with the standard silent partnership (announcements, wedding,
  solo and the 40-card option stay out); Klabberjass with the deal-until-two-
  aces partnership (its forced overtrump, comparative sequence melds and
  out-of-turn Kontra/Re/Schenken are separate blocker classes — decisions
  0011, 0013, 0006 — and stay out, recorded in the note).
- **Sheepshead** needs the assigned-team mechanic (jack-of-diamonds or
  called-ace partner) *and* a picker flow with a called-ace choice, which is
  the M6 declarer-choice class (decision 0004) applied mid-play. The
  three/four-player called-ace form is not committed here; the proposal
  unblocks the partnership itself, and the picker choice rides M6.
- **Not touched:** seat-changing (Klabberjass's partners sit opposite —
  irrelevant to play since seats are abstract), expose-on-play mechanics
  (a partnership reveal when the queen is played), and any auction change.

## Alternatives considered

- **A `teamsByCard` block on `players`** (`{"partnership": ["QC", "QC"]}`).
  Rejected: it hardcodes the *definition* in schema where only the *count*
  belongs. Sheepshead's partner card changes (jack of diamonds, called ace),
  Klabberjass's changes per deal (first two aces), and Doppelkopf has
  optional house rules (the porkers). One string mode plus ruleset effects
  expresses all three and keeps the schema out of per-game rules.
- **A new `teams.assign` mechanic phase** that runs a mini-language of its
  own. Rejected: it duplicates the effect language that already exists, and
  a mechanic would need new params, handlers and checker wiring for
  something four lines of effects express.
- **Keep `num_teams = num_seats` and model teams purely in scoring**
  (accumulate trick points per assigned side in seat vars). Rejected as the
  *only* change: it works for deal totals but not for `taken` piles,
  `tricksWon(t)`, `partner()`-based active-seat filtering, or `end.rank` on
  team scores — the pieces every point-trick game reads. With the `team()`
  hook they all work at once; without it each needs its own special case.
- **Defer until M9's two-phase play** (tarock). Rejected: the three M5 games
  are unblocked by this mechanic alone, and coupling an independent blocker
  to the deck extension slows both.
