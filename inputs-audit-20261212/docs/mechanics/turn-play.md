# The `turn-play` mechanic

`turn-play` is a general phase mechanic for games in which players take turns
and each turn is a short sequence of choices: draw then discard, ask for a
card, attack or defend, move a card between piles. The rulesets rewritten in
decision 0046 use it wherever the four example files have no mechanic that
fits.

**Status: proposed.** No example file uses this mechanic and the Parlor engine
is not in this repository, so nothing written with it has been run. This page
is the contract the rulesets assume. If the engine does it differently, the
rulesets must follow the engine, not the other way round.

## Phase parameters

| Key | Meaning |
| --- | --- |
| `firstPlayer` | Expression for the seat that takes the first turn. |
| `activeSeats` | Expression for the seats that take part. Default: every seat. |
| `nextPlayer` | Expression for the seat that plays after `seat`. Default: `nextActive(left(seat, 1))`. |
| `onTurnStart` | Effects run at the start of every turn. |
| `steps` | The steps of one turn, in order. |
| `afterAction` | Effects run after every action. |
| `endWhen` | Condition that ends the phase. Checked before each turn and after each action. |
| `onEnd` | Effects run once when the phase ends. |

A step is `{id, rule?, when?, actions}`. A step whose `when` is false, or that
has no available action, is skipped. A turn in which no step has an available
action is skipped.

## Actions

The player on turn chooses one available action of the current step.

| Key | Meaning |
| --- | --- |
| `id`, `rule` | Name of the action and the rule it implements. |
| `allowed` | Condition for the action to be offered. |
| `auto` | When true the action is taken without asking, if it is the only one available. |
| `pick` | Cards the player selects. See below. |
| `choose` | Other values the player selects. See below. |
| `require` | Condition over everything picked and chosen. The selection is legal only if it holds. |
| `effects` | Effects applied when the action is taken. |
| `then` | What happens next. See below. |

An action is available when `allowed` holds and at least one legal selection
exists for its `pick` and `choose` lists.

### `pick`

Each entry selects cards and names them `picked.<as>`.

- `from`: a zone id, a list of zone ids, or `{zone, seat}`. A seat-scoped zone
  id on its own means the zone of the player on turn.
- `count`, or `min` and `max`: how many cards. With `count: 1` the name is a
  single card; otherwise it is a list.
- `where`: condition each card `c` must meet.
- `valid`: condition the whole selection `cards` must meet.
- `blind`: the player selects face-down cards without seeing them.
- `sequential`: the cards are selected one at a time and each is shown before
  the next is selected.
- `reveal: "all"`: the selected cards are shown to every player.

### `choose`

Each entry selects a value and names it `chosen.<as>`.

- `type`: `suit`, `rank`, `int`, `seat`, `zone`, `enum` or `group`.
- `of`: the candidates, where the type does not fix them: a list of zone ids,
  a list of values, an integer range, or the groups of a zone.
- `where`: condition a candidate `x` must meet.
- `min` and `max`: select several candidates; the name is then a list.

### `then`

`nextStep` (the default) moves to the next step and ends the turn after the
last one. `repeatStep` offers the same step again. `endTurn` ends the turn.
`extraTurn` gives the same player a new turn. `endPhase` ends the phase. A
conditional form `{if, then, else}` picks one of these.

## Effects inside `turn-play`

The effect forms are those of the schema. Inside the parameters of this
mechanic, `move` accepts more than a zone id for `from` and `to`:

- a zone id: a seat-scoped zone belongs to the player on turn;
- `{zone, seat}`: the zone of another seat;
- `{ref, seat?}`: an expression that yields a zone id, for instance
  `chosen.to` or `zoneOf(picked.card)`;
- on `to` only: `at: "bottom"` puts the cards under the pile, `group` puts
  them in a group (`"new"` or an expression for an existing group) and `set`
  gives that group attributes.

`cards` accepts `all`, `top(n)`, `reversed(...)`, `shuffled(...)` or any
expression that yields a card or a list of cards. `top(n)` takes what the
pile holds when it holds fewer than `n`. Moving a pile onto itself with
`shuffled(all)` shuffles it.

Phase-level `before` and `after`, `params.effects` of `score`, and
`end.matchEffects` use plain zone ids only, as the examples do.

## Names used beyond the examples

Functions:

| Name | Meaning |
| --- | --- |
| `last(list)`, `lastN(list, n)` | Top card, or the top `n` cards, of a pile. Piles are listed bottom first, so `[0]` is the bottom card. |
| `since(list, card)` | The part of a pile from `card` to the top. |
| `adjacent(list)` | The neighbouring pairs of a pile, lower card first. |
| `concat(a, b)` | Two lists joined. |
| `.max()`, `.min()` | Largest and smallest of a list of numbers. |
| `zoneOf(card)` | Id of the zone that holds the card. |
| `zone(id, seat)` with a computed `id` | A zone chosen at run time. The checker only inspects literal ids. For a shared zone the seat is ignored. |
| `groups(zone)` | The groups of a grouped zone. A group has `cards` and the attributes set on it. |
| `deck()` | Every card of the pack in use. |
| `prevActive(seat)` | Nearest active seat going right. `nextActive(seat)` returns `seat` itself when it is active. |
| `reversed(...)`, `shuffled(...)` | Card lists for `move`. |

Game helpers, each of which the engine must supply:

| Name | Used by | Must return |
| --- | --- | --- |
| `pinochle.meld(cards, trump, 'single' or 'double')` | Pinochle, Double Deck Pinochle | Meld value of a hand as rules PIN-4.2 and PDD-4.2 list it. |
| `belote.declarations(dealtHands(), trump, team)` | Belote | Declaration points the team scores under BEL-4.1, zero for the side without the best declaration. |
| `gin.deadwood(cards)` | Gin Rummy | Lowest deadwood count of a hand. |
| `gin.deadwoodAgainst(cards, knockerCards)` | Gin Rummy | Lowest deadwood after laying off on the knocker's melds. |
| `cassino.partitions(cards, value)` | Cassino | Whether the cards split into sets that each add up to `value`. |

Other names:

- Zone `visibility: "top"`: only the top card is face up, to everyone.
- `setup.dealerRotation: "none"` for games with one player or one deal.
- Deal packets `{to, all: true}` (deal out the rest of the pack) and
  `packets: []` followed by `then` effects, for deals whose size is worked out.
- Variable types `card?`, `team?` and `string`.
- In `forEach`, `seat` binds `s` and `team` binds `t`.
- `trick-play`: `trick.ledSuit`, `trick.winningCard`, `trick.winningSeat`,
  `equalCards: "firstPlayedWins"`, a `trump` parameter that may be null, and
  a virtual trump suit `'T'` returned by `suitOf` (Skat).
- `auction.rounds` with `param: "int"` for a bid that is a number.
- Events `trumpCard` and `fished`.
