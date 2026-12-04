# Decisions

Each entry: Context, Decision, Consequences.

## 0012 — rankIndex stays the canonical ladder; declared `orders` is not a ranking (2026-12-04)

**Context.** The M7 Schnapsen probes exposed that `rankIndex('natural', rank)`
was a fixed A-low ladder while catalogue strength defs assume A-high, so an
ace lost to the two of the led suit in briscola, whist, pitch, belote, skat,
spades, oh-hell and euchre. A first fix made `rankIndex` read the ruleset's
declared `orders.natural` positionally. Testing that fix against the whole
catalogue showed the field cannot bear that weight: its 33 declared lists
come in three incompatible shapes (ascending 2..A / 7..A ladders; strict
descending A..2 ladders; and non-monotonic display lists such as whist's
A,2,..,K, whose positional reading would rank the two above the king, and
president's 2,A,..,3). No single convention orders every family correctly.

**Decision.** `rankIndex(order, rank)` keeps the canonical A-low ladder
(Joker above the top) as the DSL's `natural` order — it is the order
klondike foundations, rummy sequences and spider building already rely on.
`parlorlab.context.rank_index_for` exists for FUTURE rulesets that declare a
real low-to-high ranking and is not wired into the expression environment.
A ruleset whose capture strength differs from natural expresses it in its
own `strength` def with an explicit rank chain (the pattern catalogue
decision 0019-ecarte documents). `climbing._rank_higher` reads a declared
order when present with first = strongest (president is the only climbing
ruleset), else the president ladder. The eight defective catalogue strength
defs are recorded in `findings/catalogue-strength-defs-assume-ace-high.json`;
`inputs/` is never edited.

**Consequences.**
- Geist8's own proposed rulesets (Tute, Schnapsen, Sixty-Six) must carry
  explicit rank chains in their strength defs, not bare `rankIndex`.
- Catalogue trick games in the snapshot mis-rank the ace; playtests stay
  blind (structure/finish checks), so the finding is the deliverable.
- `orders.natural` remains display data; any future schema extension should
  either define direction explicitly or drop the field for ranking use.
