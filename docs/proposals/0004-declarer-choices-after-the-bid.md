# 0004 — Declarer choices after the bid (post-bid auction rounds)

**Status:** proposal for M6. Unblocks decision 0004 (Bavarian Schafkopf:
Rufer's called ace, Solo's named trump) and feeds the Sheepshead picker flow
(decision 0005's rider). Also gives Five Hundred's Joker nomination (decision
0042, deferred there) a home once M4's jokers are combined with it.

## Problem

Some auctions end with a second speech the winner makes alone, after the
field has stopped bidding:

- **Bavarian Schafkopf (Rufer/Sauspiel):** the declarer calls a non-trump
  ace; whoever holds that ace is the declarer's hidden partner. The call
  must be captured as a deal variable so `holderOf()` can resolve the
  partner (decision 0004 records that `holderOf` already exists — the
  missing piece is the declarer's "name a card/suit" round).
- **Bavarian Schafkopf (Solo):** the declarer names the trump suit. Same
  shape: a suit-valued call only the declarer may make.
- **Sheepshead (picker):** the picker either picks the blind or calls an
  ace — the same declarer-only round, followed by an M5-style assignment
  from the called card.

`auction.rounds` already supports multiple rounds with per-call `sets`,
`param`/`paramTo` capture and an `allowed` expression. Two things stop it
from expressing the declarer's speech today:

1. **The rotation does not restart at the declarer.** Each new round begins
   at `firstBidder` (`_rotation_start`), not at the seat the previous round
   produced. The declarer's call would be taken from the wrong seat.
2. **An ineligible turn dead-ends the phase.** Only the seat the rotation
   points at is offered moves. In the declarer's round, every *other* seat
   has no legal call — with `allowed: "seat == deal.declarer"` on every
   call, any turn but the declarer's offers zero moves and the game hangs
   (probed: round 1 opened at seat 2 with declarer 0 → `legal_moves == []`).
   There is no "this seat has nothing to say; skip them" rule.

## The smallest change

Two new optional params on an `auction.rounds` round:

```jsonc
{"id": "call", "rotateTo": "deal.declarer", "skipWhen": "seat != deal.declarer",
 "calls": [{"id": "callAce", "param": "suit", "paramValues": ["C","D","H","S"],
            "paramTo": "deal.calledSuit"}],
 "endWhen": "deal.calledSuit != null"}
```

1. **`rotateTo` (expr → seat):** when the round opens, the rotation starts
   at the seat the expression names instead of `firstBidder`. Read once,
   when the round becomes current.
2. **`skipWhen` (expr → bool, evaluated with `seat` bound to the current
   turn):** if true, the seat has nothing to say this round. The mechanic
   advances the turn silently (one `{event: "skip", seat}` log entry) and
   offers moves to the next seat. A round where every seat but the actor
   is skipped costs no moves; if *no* seat can ever act the round still
   terminates after one full circuit of skips (the existing
   `called >= num_seats` rule then opens the next round or closes the
   auction).

Both default to absent — no existing ruleset changes, and the checker's
round/call validation is unchanged (the params live inside the round, which
is already free-form).

### The declarer's post-bid round then reads, end to end

- Round 1 (the ladder): `ruf`/`solo` bids via per-call `sets` writing
  `deal.bid[seat]` and `deal.declarer`, exactly as Pinochle and Oh Hell do
  today (the auto-set of `deal.declarer` after a numeric auction also
  exists).
- Round 2 (`rotateTo: "deal.declarer"`, `skipWhen: "seat !=
  deal.declarer"`): one `param` call whose `paramTo` writes
  `deal.calledSuit` (Solo) — or, for the Rufer's called *ace*,
  `paramValues` over suits with a def mapping suit → ace id, and the
  partner resolved by `holderOf(calledAce())`.
- The M5 assignment effects then run where the ruleset needs them
  (`deal.then` or `onCall` then-effects): Schafkopf's partner =
  `holderOf(calledAce())`, expressed with the ordinary effect language.

## Scope and what stays out

- **Unblocked by this mechanic alone:** Bavarian Schafkopf (Rufer + Solo
  core; Tout/Sie ride the same contract vars) — ruleset under
  `proposed-rulesets/0004/`. Napoleon's *first-lead trump* needs no engine
  change at all (probed: `onCardPlayed` with
  `{"if": "trick.number == 0 && trick.count(c, true) == 1", "then":
  [{"set": "deal.firstLeadSuit", "to": "c.suit"}]}` plus
  `trump: "deal.firstLeadSuit"` and a matching `strength` def attribute
  tricks correctly) — its ruleset lands under `proposed-rulesets/0020/`
  in this milestone because the ROADMAP pairs the two games, with the
  proposal for its own blocker recorded as resolved-by-proof in the note.
- **Sheepshead's picker flow** needs the M5 assignment plus the exchange
  of the blind (`exchange.kitty`, exists) and this round; it stays deferred
  until the wheel-auction shape (picker choosing among passing players) is
  needed — the called-ace path alone does not make the game.
- **Out of turn speech** (Coinche's doubling, Klabberjass's Kontra) is the
  M8 class (decision 0006), not here: this proposal only makes *one seat*
  able to speak in a round, at the auction's own turn order.
- **Naming a card rank (not a suit)** — Five Hundred's Joker nomination —
  works through the same `param` call shape once M4 and this combine; no
  further change is planned.

## Alternatives considered

- **A `declare` mechanic phase** with its own mini-language of
  choices. Rejected: it duplicates `auction.rounds`' call machinery; the
  post-bid speech *is* an auction round with one speaker.
- **Auto-skip ineligible seats everywhere** (no `skipWhen`; always skip a
  turn with no allowed calls). Rejected: silent skipping changes existing
  games' failure modes — an auction whose `allowed` is miswritten would
  spin through the table and close instead of faulting loudly. An explicit
  `skipWhen` keeps the misconfiguration visible.
- **A dedicated `declarerCalls` param on the auction** (one declarer call
  after `allSeatsHaveBid`). Rejected: it hardcodes the *who*; Sheepshead's
  picker speaks before the auction closes, and a two-round auction with
  `rotateTo`/`skipWhen` expresses both flows with one mechanism.
- **Extend `_rotation_start` to "continue from where round 1 ended".**
  Rejected: the declarer is not always the last speaker (a call can end
  the round early via `endWhen`); naming the seat explicitly is the
  truthful rule.

## Round-level all-pass (the thrown-in hand)

A third param rounds needed in practice: **`allPass` on the round** (the
auction params already had one for the whole auction). Schafkopf throws the
hand in when nobody announces — but a round-level redeal must not fire when
the round *did* speak. So the round form takes a `calls` list (default
`["pass"]`): the redeal/end fires only when every call made in that round
was one of those passive calls. An announce among the calls means the round
spoke and play follows.

```jsonc
{"id": "announce", "allPass": {"action": "redeal"}, "calls": [...]}
```

Existing auctions are unaffected: no `allPass` on the round, no change.
