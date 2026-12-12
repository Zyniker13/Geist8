# Interpreter support

Rulesets in `inputs/rulesets/` that the interpreter cannot fully support,
with the reason. Entries here are the honest escape hatch from the
"100 games to a finish" bar: everything else in the catalogue plays and
finishes.

## spades.standard

- **Status:** plays legally end to end, but does not reach a finish under
  the harness's symmetric naive policies.
- **Rule:** none — the interpreter scores spades rule-exactly (verified by
  direct observation of the score effects).
- **Reason:** spades accrues bags for overtricks *and* shortfalls, so a
  game only ends when one team reaches the 100-point target. Equal naive
  players bid inaccurately (total bids ≈ 11–14 against a fixed 13 tricks)
  and, once their contracts are met, duck — but with all four seats
  ducking the leader always wins, so unwanted tricks pile up. A -100 bag
  penalty lands roughly every four deals and the score drifts to deep
  negatives forever. Nine heuristic variants (including nil calls with
  partner cover, observed paying out +100 twice in one run) all finished
  zero of eight seeds within 4k–15k moves.
- **What would fix it:** a genuinely skilled bidding policy (for example
  Monte-Carlo trick simulation) so that total bids track 13 closely and
  bags stay near zero. Out of scope for the reference harness; recorded
  for the playtester milestone.


## klondike, freecell, spider (solitaire.turn)

**Status: plays legally end to end; does not reach a finish under the
reference harness's naive policies (2026-12-04).**

The mechanic itself is implemented and verified: tableau deal shape
(freecell all face up; klondike ascending, top card up; spider 10
columns of a two-deck game), legal move generation per ruleset
(freecell free-cell capacity 4, klondike draw-3/recycle, spider
same-suit run segments), exposing the card beneath a moved run, and
full-card conservation through stuck-deal redeals.

Why no finish: these games need deliberate play. Uniform random play
never leaves the opening (freecell's foundation stayed at 0 for 20,000
moves under uniform random — free-cell shuffling is reversible, so play
cycles rather than stalls). A deterministic greedy policy (foundation
first, then stacks, then stock calls, with an immediate-reversal guard)
reaches real progress but no win: across 15 seeds observed within 2,000
moves, foundations reached at most 17 of 52 cards (mostly ≤ 4). Greedy
play buries the low cards it needs; real wins require lookahead
(freecell solvers use search or multiple tableau-park slots), which is
policy engineering for the M3 playtester, not rules interpretation.

- **What would fix it:** a heuristic/searching policy for patience
  games (e.g. Monte-Carlo rollout over foundation progress, or the
  classic "empty a column, park kings high" heuristics). Recorded for
  the playtester milestone alongside the spades entry above.

## golf (solitaire.golf)

**Status: plays and finishes — 1,000/1,000 seeded matches clean (2026-12-10).**

The real Golf (patience, a.k.a. One Foundation): seven columns of five, all
face up; one pile built one rank up or down from its top, any suit, no wrap,
nothing on a king; the stock turned only when nothing plays; no redeal. The
deal is over when the stock is empty and no column top can be played, scored
by the cards left in the columns; a nine-hole match ranks by total. This is
`golf.patience`, a distinct id from the snapshot's multiplayer `golf.standard`
(a different draw-and-discard game). Mechanic `solitaire.golf`; decision 0039.
The earlier klondike-style `golf.standard` ruleset (0/1000, documented
exception) was the wrong game and is replaced.

## bakers-dozen (solitaire.turn, style bakersDozen)

**Status: plays legally end to end; does not reach a finish under the
reference harness's naive policies (2026-12-10).** Thirteen columns of four,
all face up, with every king sunk to the bottom of its column at deal; build
down regardless of suit, one card at a time; four suit foundations ace-up; no
stock; an emptied column is never refilled. The real game (Wikipedia/PySolFC/
Morehead p.199), rebuilt per the 2026-12-08 correction — the earlier
klondike-style ruleset (opposite-colour stacking, a stock, king-to-ace empty
fills) was the wrong game. Like klondike/freecell/spider, Baker's Dozen is a
hard patience game: about one deal in two is winnable, but only with deep
search, so naive play neither wins nor reaches a truly dead position. Recorded
as a documented exception. Mechanic `solitaire.turn` style `bakersDozen`; the
deal mechanic gained a `kingsToBottom` packet option.

## forty-thieves (solitaire.turn, style fortyThieves)

**Status: plays legally end to end; does not reach a finish under the
reference harness's naive policies (2026-12-10).** Two decks (104 cards) into
ten columns of four, all face up (the forty); build down by the same suit, one
card at a time; any card fills an empty column; eight foundations ace-up, two
per suit; the stock drawn one at a time to a playable waste, passed once. The
real game (Wikipedia's Napoleon at St Helena, Morehead & Mott-Smith p.118,
Crépeau pp.258-260), rebuilt per the 2026-12-08 correction — the earlier
ruleset (eight columns of thirteen, opposite-colour stacking, no stock) was the
wrong game. The foundation rule gained a `runs` parameter (default 1; Forty
Thieves passes 2) so a suit holds two incomplete runs. Like klondike/freecell/
spider, Forty Thieves is a hard two-deck patience game (about one deal in ten
is winnable), so naive play neither wins nor reaches a truly dead position.
Recorded as a documented exception. Mechanic `solitaire.turn` style
`fortyThieves`.

## yukon (solitaire.turn, style yukon)

**Status: plays legally end to end; does not reach a finish under the
reference harness's naive policies (2026-12-10).** Seven columns of 1,6,7,8,9,
10,11 with the top five cards of each face up and the rest face down; no
stock. Any face-up card moves with the cards on top of it (the cards below
need not be ordered); the landing card and the target must be a descending
alternate-colour sequence; an empty column takes a king-led tail; four suit
foundations ace-up. The real game (Wikipedia, Roya p.47), built per the
2026-12-08 correction — decision 0038 had it blocked on a "single suit-agnostic
foundation" that is wrong. The deal mechanic gained a `faceUpCount` packet
option; `solitaire.turn` gained style `yukon` (`_yukon_moves`/`_yukon_tail`/
`_yukon_can_land`). Like klondike/freecell/spider, Yukon is a hard patience
game (a real win needs deep search), so naive play neither wins nor reaches a
truly dead position. Recorded as a documented exception. Decision 0040.

## canfield (solitaire.turn, style canfield)

**Status: plays legally end to end; does not reach a finish under the
reference harness's naive policies (2026-12-10).** A thirteen-card reserve
(the demon, top turned up) beside four foundations that build up in suit,
wrapping from king to ace; the tableau packs down in alternating colour,
turning the corner ace-to-king; the stock is dealt in packets of three to the
waste; the reserve's top is used whenever possible. The real game (Wikipedia,
Parlett pp.149-150, Morehead & Mott-Smith p.25), built per the 2026-12-08
correction — decision 0038 had it blocked on a "single suit-agnostic
foundation" that is wrong. `_foundation_ok` gained a `wrap` option (king-to-ace;
default no-wrap); the deal mechanic gained a `flipTop` param and columned
`each`; `solitaire.turn` gained style `canfield` (`_canfield_moves`). Like
klondike/freecell/spider, Canfield is a hard patience game (about one deal in
thirty is winnable), so naive play mostly runs to the move bound. Recorded as a
documented exception. Decision 0041.

## aces-up (solitaire.turn, style acesUp)

**Status: plays and finishes — 1,000/1,000 seeded deals clean (2026-12-10).**

The real Aces Up: four piles of cards, discard all but the highest of each
same-suit pair of tops (aces rank high), fill an empty pile from another top
only when the fill progresses (creates a same-suit pair, enabling a discard —
a pointless shuffle is never offered, so the deal always terminates), deal the
next four when no move remains; win by leaving only the four aces. No
foundation, no stock cycling. Mechanic `solitaire.turn` style `acesUp`
(`legal_aces_up_moves`/`_aces_up_discards`/`_aces_up_fill_progress`). The M13
clean criterion met: every deal ends with the stock exhausted and nothing
playable, scored by cards left.

## pyramid (solitaire.turn, style pyramid)

**Status: plays and finishes — 1,000/1,000 seeded deals clean (2026-12-10).**

The real Pyramid: a 28-card pyramid (rows 1-7), all face up; remove pairs of
uncovered cards whose values total 13 (aces 1, kings 13; a lone king removes
alone); draw the stock to the waste and match the waste's top with any
uncovered card; the deal ends when the stock is exhausted and no pairs remain,
scored by cards left in the pyramid. Mechanic `solitaire.turn` style `pyramid`
(`_pyramid_moves`/`_pyramid_uncovered`/`_pyramid_pair_ok`/`_pyramid_apply`);
the deal mechanic gained a `pyramid` packet option (triangular row-major deal).
The M13 clean criterion met: every deal ends with the stock exhausted and no
pairs left.

## gaps (solitaire.turn, style gaps)

**Status: plays and finishes — 1,000/1,000 seeded matches clean (2026-12-10).**

The real Gaps (Montana): four rows of thirteen, all face up; the four aces are
discarded; a gap is filled by a card of the same suit and one rank higher than
the card to its left (a gap right of a king is dead); the deal ends when no gap
can be filled, scored by cards left out of order; three rounds by default.
Mechanic `solitaire.turn` style `gaps` (`_gaps_moves`/`_gaps_can_fill`/
`_gaps_apply`/`gaps_done`); the deal mechanic gained a `rows` packet option
(rows of `each`, row-major, `discardRanks` to a discard zone). An engine fix
accompanies it: `_start_deal_cycle` completes a deal cycle that starts with no
legal move (looping through score and redeal) instead of parking on a phase
with no moves. The M13 clean criterion met.

## la-belle-lucie (solitaire.turn, style belleLucie)

**Status: plays and finishes — 1,000/1,000 seeded deals clean (2026-12-10).**

The real La Belle Lucie (fan family): seventeen fans of three cards plus a
single, all face up, no stock; a fan's top moves onto a higher card of the same
suit; the foundations build up by suit from the ace; an empty fan is never
refilled, even with a king. Mechanic `solitaire.turn` style `belleLucie`
(`_belle_lucie_moves`/`_belle_lucie_can_stack`/`_belle_lucie_apply`/
`belle_lucie_done`); the deal mechanic gained a `fans` packet option (fans of
`each`, remainder as one extra fan). The M13 clean criterion met: every deal
ends with no fan's top playable.

## accordion (solitaire.turn, style accordion)

**Status: plays and finishes — 1,000/1,000 seeded deals clean (2026-12-10).**

The real Accordion (The Idle Year / Tower of Babel): the whole deck in a single
line of 52 single-card piles; a pile moves onto its immediate left neighbour or
three piles to its left when the top cards share suit or rank; gaps fill by
moving left; the deal ends when no pile can move or all cards are in one pile,
scored by moves. Mechanic `solitaire.turn` style `accordion`
(`_accordion_moves`/`_accordion_can_move`/`_accordion_apply`/`accordion_done`).
The M13 clean criterion met: every deal ends with no pile movable or all cards
compressed.

## russian-bank, spite-and-malice (patience.turn)

**russian-bank plays and finishes: both seats can stop from the first
turn (RB-3.1), the round ranks by foundation size then tableau size
(RB-4.1), and 100/100 seeds finish within 400 moves under random play.**

**spite-and-malice plays legally end to end but does not reach a finish
under the harness's naive policies (2026-12-04).** The mechanic is
implemented and verified: two private 52-card stocks, a single tableau
pile per seat, king-wild stacking (SM-2.2), ace-start ascending
foundation (SM-2.3), alternating turns, and full 104-card conservation
through the pass loop. But the catalogue gives each seat exactly one
tableau pile built downward: once a low card tops the pile, the cards
beneath can never reach the ascending foundation, while the stock draw
(RB/SM-2.1's first alternative) stays legal forever — play cycles
instead of stalling, and no seat ever reaches 52 foundation cards under
random or greedy play (0/12 seeds in 20,000 moves).

- **What would fix it:** multiple tableau piles per seat (the standard
  spite-and-malice has four, giving low cards somewhere to go), which
  the catalogue's single `tableau` zone does not express. Recorded for
  the proposals (a multi-pile or per-seat-column zone shape).

## beggar-my-neighbor (beggar.turn)

**Status: plays legally, cannot finish as catalogued (2026-12-03).**

The mechanic itself is implemented: seats play the top card to a shared
table in turn (BMN-3.1), a rank matching the previous top takes the whole
table into the hand plus one from the stock (BMN-3.2), otherwise the pile
passes to the next seat (BMN-3.3).

The catalogue's own deal stops it: BMN-1.1 gives each seat only 5 cards
with the remaining 32 as a face-down stock, and BMN-3.2 is the ONLY rule
that draws from the stock. If a full lap passes with no rank match, every
hand empties while the stock stays full: no seat can play, no seat can
match and draw, and the end condition (`stockCount() == 0`) can never be
reached. Measured across seeds: 0/10 finishes at 4 players, 0/10 at 6,
3/10 at 8 — the dead state is common, not rare.

A real beggar-my-neighbor deal gives every player 1/4 of the deck (13
cards, no stock). Two independent causes meet here:

1. The ruleset's own deal contradicts the game it encodes (the standard
   game has no stock at all).
2. The engine needs a documented stall rule for "no seat can act and the
   end condition is unreachable" — families that hit it report it here.

**Proposal (for the schema-extension milestone):** a `stall` clause on
`end` — `stall: {when: "no seat can act", resolution: "leaderByStock"}`
or similar — so an unfinishable-by-rules deal still terminates and the
end condition evaluates once. Without it, the interpreter must either
loop forever or invent a rule the ruleset does not state.

## oh-hell.standard, contract-bridge.rubber (bidding phases)

**Status: oh-hell RESOLVED under the heuristic (982/1000, 2026-12-12);
contract-bridge still an exception (0/200, decision 0069).** Both are the
same class as spades: a bidding game whose end condition needs contracts
that resolve.

- **oh-hell** (OH-4.1): ladder deals 1..12, target 100. Equal random
  players' bids don't track their tricks, so most seats miss and the
  penalty makes score drift downward — it reached −5530 across seats in
  20,000 moves with only single deals ever reaching +10. The target is
  approached only by players whose bids are accurate. **Under the M24
  heuristic (bid + bid-exactness play) it finishes 982/1000, clean.**
- **contract-bridge.rubber** (BRG-5.1/5.5): a random auction ends on the
  ladder cap every time (all 64 auctions observed landed on 7NT), the
  declarer never makes 13 tricks, so below-the-line never reaches 100
  and `match.games` stays 0 forever while honors pile above the line
  (9,600+ points). The rubber can never complete. **The M24 heuristic does
  not fix it: the sparse [1, 7] ladder (BRG-2.2) still climbs to 7NT and the
  declarer never makes 13 tricks under random defence (decision 0069).**

Both are implemented and rule-exact (bidding ladder, contract scoring,
rubber bonus expressions verified); the failure is policy, not
interpretation.

- **What would fix it:** a bidding policy that estimates its own trick
  count (Monte-Carlo or hand-strength heuristics), as for spades. The M24
  heuristic does this for oh-hell; bridge needs a ladder-aware bid or a
  heuristic defence (decision 0069).

## pedro.proposed (bidding phases)

**Status: play legally; 847/1000 under the heuristic, short of 950
(2026-12-12, decision 0069).** The same class as oh-hell and bridge: Pedro /
Cinch bids a point total (7..14) and the bidding team's score moves with
the contract — make it and the team adds its trick points, set it and the
team SUBTRACTS the bid (PD-5.1).

- **pedro.proposed** (PD-2.1/PD-5.1): under uniform random play the
  bidder always takes the maximum legal bid (the ladder offers every
  higher rung and random picks one), the 6-card post-purge hands rarely
  produce 7+ points for the declaring team, so almost every deal is set
  and the bid penalty drives both team scores negative (a 200-deal probe
  reached −13,711/−14,261). The cumulative 62 target is approached only
  by bidders whose contracts are accurate. **Under the M24 heuristic it
  finishes 847/1000, clean — short of the 950 target; the random defence
  sets enough contracts that the target is reached in 847 of 1,000 games.**
- The mechanics themselves are rule-exact: the purge-and-replenish
  (dealer takes every remaining trump, conservation verified), the
  pedro/low-pedro strengths, the trick-winner scoring, the make/set
  score effect, and the trump two's deal-time point (the twoHolder
  snapshot matched the actual holder on every seed checked; seed 1's
  delta decodes exactly: defense +6, bidder −14 set + 1 trump-two = −13).

- **What would fix it:** a bidding policy that estimates its own point
  count (the pedros are known at bid time, as in oh-hell's fix list). The
  M24 heuristic does this; the remaining gap to 950 is the random defence
  setting contracts (decision 0069).

## preferans.standard (bidding phases)

**Status: play legally; 0/200 under the heuristic — the solo contract under
`teams: none` is the exact rule that stops it (2026-12-12, decision 0069).**
The same class as pedro/oh-hell/bridge: Preferans bids a 6–10 trick contract
plus trump, and the soloist's score moves with the contract — make it and the
declarer adds the contract value, fail it and the declarer subtracts it, with
the whisters' whist/dump tiers on top.

- **preferans.standard** (PF-5.1): under uniform random play the bidder
  always takes the maximum 6–10 trick bid and the 10-card post-talon hands
  rarely produce 6+ declarer tricks, so almost every deal is set; the pool
  penalty drives all three scores negative and the 600 target is never
  reached. With the target at 100 (a probe value), the game finishes in 2–5
  deals — the mechanics work, the target is a policy limit. **Under the M24
  heuristic it is still 0/200: `teams: none` means the declarer must make a
  7+ contract alone against two self-interested defenders, and random defence
  wins enough to set it in ~174 of 216 deals; the whist/dump penalties then
  outweigh the makes (decision 0069).**
- The mechanics are rule-exact: the whist round (rotateTo + skipWhen
  declarer — the defenders choose whist/noWhist, decision 0066), the
  play-in-the-light (the dummy `seats` list gives a whister both defenders'
  face-up hands), the talon exchange (the declarer takes the two talon cards
  and discards), and the three-tier whist/pool/dump ledger against the
  defenders' quota.
- **What would fix it:** a bidding policy that estimates its own trick
  potential (as in oh-hell's and pedro's fix list).
