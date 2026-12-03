# DSL surface survey (from `inputs/`, 2026-12-02)

What the interpreter core (M1/M2) must handle. Facts read off the snapshot; this file is
the working map so later steps don't re-scan the whole catalogue.

## Documents

- `parlor.ruleset/1` base rulesets (34: 6 examples + 28 catalogue) and `parlor.overlay/1`
  overlays (2 kinds: `variant`, `house`). Overlays carry `options` overrides + JSON-Patch-like
  `patch` ops (`add`, `replace`, `append`, `remove`) with paths like
  `/phases/byId/score/params/effects` (a *named-index* path dialect: `byId/<phase-id>`,
  `/options/byId/<option-id>/default`, `/defs/<def-key>`).
- Top-level required keys: format, id, game, kind, version, engine, name, summary,
  classification, sources, players, deck, orders, options, rules, zones, vars, defs,
  setup, phases, end, display, ai (+ optional description, author, teaching).
- `players`: `counts` list, `default`, `teams` ("none" so far).
- `deck`: `base` ∈ {french-52, euchre-24} in this snapshot, `copies` (2, 4), `remove`,
  `add`. Deck size = (base − remove) × copies + add.
- `orders`: named rank orders (`natural` is the common one; manille has 10 high).
- `options`: typed (enum/int/bool), each with `default` + `rules` refs.
- `vars`: scoped variables — scope ∈ {match, teamMatch, seatMatch, deal, teamDeal,
  seatDeal}, type ∈ {int, bool, suit, suit?}, `initial` stringified ("0", "false", "null").
  Prefix addressing: a seatMatch var may be read as `match.x` or `seat.x` (SCOPE_FOR_PREFIX).
  Builtin `deal.index` needs no declaration.
- `defs`: user functions `name(args) -> type` → single expression string. Exprs are a small
  ternary-laden DSL: `?:`, `&&`, `||`, `!`, `==`, `!=`, `>=`, `+ - * %`, `in [list]`,
  index `[i]`, `zone('id')`, `options.x`, `match.x`/`deal.x`/`seat.x`, function calls.

## Phases (mechanics) seen

deal(34), score(28), trick-play(13), auction.rounds(5), melding.turn(3), solitaire.turn(3),
patience.turn(2), fishing.capture(2), meld.declare(2), auction.ladder(2), and one each:
beggar.turn, fishing.turn, passing.turn, war.round, climbing.round, shedding.turn,
draw.turn, layout.turn, memory.turn, beating.turn, exchange.pass, exchange.discardTo,
reveal.starter, count-play, show, exchange.kitty.

## Key param vocab (per mechanic)

- deal: `packets` (to/each — per seat; to/count — total; to/columns+ascending+topFaceUp;
  distribution "6-6-6-5..." for spider; faceDown), `turnOver` (stock→discard flip),
  `redealIf`, `source`, `then`.
- trick-play: `tricks` (int | "untilHandsEmpty"), `activeSeats` (expr), `trump` (expr |
  "none"), `strength` (def name), `suitOf` (def, euchre left bower), `order` ("natural"),
  `follow` {mustFollow, rule}, `firstLeader` (expr | holderOf/left/nextActive),
  `leadAllowed`/`playAllowed` {expr, otherwise, rule}, `winner` ("highestTrumpElseLedSuit" |
  "highestOfLedSuit" | "highestLedSuit" | "briscolaWinner"), `winnerRule`, `nextLeader`
  ("winner"), `onCardPlayed`/`onTrickEnd` (effect lists), `dummy` (bridge), `claims`.
- auction.rounds: `firstBidder`, `rounds[]` {id, calls[] {id, allowed, param, sets, alone},
  before}, `onCall`, `endWhen` (expr | "allSeatsHaveBid"), `allPass` {action: redeal*|void}.
- auction.ladder: `ladder` {levels: ints or suit names}, `calls`, `end`
  {consecutivePassesAfterBid | onAccept}, `result` {contract, declarer{set, rule}},
  `doubleRule`, `allPass`.
- melding.turn: `draw` {from, orDiscard, pickupPile}, `discard`, `melds` ["set","run"],
  `meldRule`, `knock` {maxDeadwood}, `goOut` {when: "wholeHandMelded"}, `stockExhausted`.
- fishing.turn (go fish): `ask` {rank: heldInHand}, `hit` {takeAllOfRank, goAgain},
  `miss` {draw, goAgainIf}, `setAside` {fourOfAKind, to}, `refill`, `endDealWhen`.
- fishing.capture (scopa/cassino): `play` {oneCard, to, faceUp}, `capture` {value: def,
  match: "singleOrSetSum", choice, to, sweep{if, record}}, `staggeredDeal` {refill, when,
  from}, `endDealWhen`, `leftover` {from, to, toSeat}.
- solitaire.turn: `draw` {from, to, count}, `recycle`, `moves[]` {from, to, legal: def,
  single}, `emptyColumn` {accepts}, `dealFromStock`, `runMove`.
- patience.turn (2p russian bank / spite-malice): `firstPlayer`, `order`, `moves[]`,
  `stop`.
- war.round: `reveal` {card: topOfPile, simultaneous}, `compare` {higherWins,
  winnerTakesAll, to}, `war` {onTie, faceDown, faceUp, cannotPayLoses}, `actionCap`.
- beggar.turn: `open`, `play`, `match` {by rank, onMatch{takeAll, to, draw}, onNoMatch
  {passPile, to}}, `actionCap`.
- passing.turn (old maid): `show` {card: anyFromHand, to: nextPlayer}, `match` {takePair,
  to, goAgain}, `noMatch` {keepShown, passTurn}, `endDealWhen`.
- climbing.round (president): `firstLeader`, `order`, `lead`, `legal`, `pass`,
  `roundEndsWhen`, `onRoundEnd`, `nextLeader`, `endDealWhen`.
- shedding.turn (crazy eights): `draw`, `play`, `legal` ("matchesTopOrEight"), `wild`
  {rank: "8", changesSuit}, `cannotPlay` {drawThenPlay}, `endDealWhen`.
- draw.turn (golf): `draw` {from, orDiscard}, `swap` {from, to, optional}, `knock`
  {endsDeal}.
- layout.turn (sevens): `firstPlayer`, `order`, `play`, `legal`, `cannotPlay` {pass}.
- memory.turn (concentration): `flip` {count, from}, `match` {sameRank, takeTo, goAgain},
  `noMatch` {flipBack, passTurn}, `endGameWhen`.
- beating.turn (durak): `firstAttacker`, `attack`, `defend` {legal, cannotBeat
  {drawToRefill, elseTake}}, `throwIn`, `tableClearsWhen`, `onTableClear` {swapRoles}.
- exchange.pass (hearts): from/via/to/count/target/simultaneous/revealTo.
- exchange.discardTo (cribbage crib): count/from/to/simultaneous.
- exchange.kitty (euchre pickup): seat/take/discard/discardTo/skipIf.
- reveal.starter (cribbage): cutBy/from/to/minCutDepth.
- count-play (cribbage pegging): from/to/sequence:"count"/valueOf/limit:31/go
  {lastCardPoints, exactLimitPoints}/pointsOnPlay/award/returnCards.
- show (cribbage): order[] {zone, seat, award, isCrib}/with/points: helper/manual/muggins.
- score: `effects` (effect list) + `choices` (hearts moon).

## Effects language

{set: addr, to: expr} | {add: addr, value: expr} | {let: name, be: expr} |
{if: expr, then: [...], else: [...], rule?} | {forEach: seat|team, do: [...]} (also
older {for: x, in: expr, do: [...]} in 3 files) | {move: {from, to, toSeat|toTeam,
cards: "all"|expr|playedBy(s)}} | {note: str}. Effects appear in score.effects,
onTrickEnd, onCardPlayed, phase before/after, end.matchEffects.

## End

`check`: "afterDeal" (per-deal check → match continues until `when`) | "continuous"
(solitaire: game over when `when`). `rank`: "ascending(match.score)" /
"descending(match.score)" / "ascending(handCount)" / "ascending(moves)"; `ties`: shared |
impossible.

## Engine builtins the snapshot assumes (calls not defined in defs)

Context: seat(s), seats(), teams(), team(s), partner(s), opponents(s), left(seat, n?),
dealer, deal.index, trick.number, trick.winner, winner(), loser(), pone(), lastDealt(),
holderOf('2C'), nextActive(seat), playedBy(s), hand(s), handCount(s), layout(s), pile(s),
zone('id', seat?), zoneCount(), stockCount(), dealtHands(), foundations(),
tricksWon(team), meldTotal(), top(zone), isGin(s), declarerTricks(), declarerPoints(),
declarerWins, vulnerable(t) [bridge def], options.*, match.*, deal.*, seat.*,
match score indexing `match.score[seat-expr]`, `deal.bid[seat]`.
Card: c.id, c.rank, c.suit, colorOf(suit), isRed(suit), rankIndex(order, rank), cardValue
(a def), int(x), suit 'H' literals, card id literals '2C'.
Aggregate: sum, max, count, map(f), filter(f), exists(f), contains, `.count()`, `.sum(f)`.
Namespaced game helpers to hardcode: bridge.score/honors, cribbage.handScore/pegPoints,
scopa.prime, cassino.bigCasino/littleCasino, skat.sum, cards.sum.

## Deal semantics

- `each: n` → n cards to every seat's zone (hands).
- `count: n` → n cards total into the zone (war: 26 total split round-robin to 2 players;
  euchre kitty count 4 to shared zone).
- `columns: k, ascending, topFaceUp` → klondike tableau (1..k cards, last face up).
- `distribution: "6-6-6-6-5-5-5-5-5-5"` → spider tableau columns.
- turnOver: flip top of stock to another zone after deal.

## Notes

- The checker (`inputs/scripts/consistency.py`) validates structure only; semantics live
  in the interpreter.
- `winner()`/`loser()` in gin are engine builtins implied by melding.turn knock/goOut.
- old maid score phase has only a `note` (no real scoring); end ranks by handCount.
- euchre `end.rank` uses `teams()`; `activeSeats` filters partner when going alone.
- `afterDeal` end check runs after each deal cycle (deal→play→score loop) — match is a
  sequence of deals; `continuous` is single-deal solitaire.
