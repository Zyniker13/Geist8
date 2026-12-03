"""Expression context: resolves names and builtin functions against GameState."""

from __future__ import annotations

import random
from collections.abc import Mapping
from dataclasses import replace
from typing import Any

from .expr import EvalContext
from .state import Card, GameState, Seat, Team


def _rank(card: Card) -> str:
    return card[:2] if card.startswith("10") else card[0]


_RANK_ORDER = {"A": 14, "K": 13, "Q": 12, "J": 11, "10": 10}


def rank_index(order: str, rank: str) -> int:
    ranks = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
    if order != "natural":
        raise ValueError(f"unknown order {order!r}")
    try:
        return ranks.index(rank)
    except ValueError as e:
        raise ValueError(f"unknown rank {rank!r}") from e


def _suit_color(suit: str) -> str:
    return "R" if suit in ("H", "D") else "B"


def _seat_of(v: Any) -> Seat:
    return int(v)


def build_ctx(state: GameState, rng: random.Random | None = None) -> tuple[GameState, EvalContext]:
    """Build the expression environment for `state`. `let` bindings mutate the
    returned context's functions dict; the state comes back (possibly unchanged)."""
    lookup_names: dict[str, Any] = {
        "dealer": state.dealer,
        "deal_index": state.deal_index,
    }

    def lookup(name: str) -> Any:
        if name in lookup_names:
            return lookup_names[name]
        if name == "options":
            return dict(state.options)
        if name in ("match", "deal", "seat", "team"):
            return _VarView(state, name)
        if name == "trick":
            return _TrickView(state)
        raise KeyError(f"unknown name {name!r}")

    functions: dict[str, Any] = {
        "seats": lambda: list(range(state.num_seats)),
        "teams": lambda: list(range(state.num_teams)),
        "left": _left(state),
        "partner": _partner(state),
        "opponents": _opponents(state),
        "rankIndex": rank_index,
        "colorOf": _suit_color,
        "isRed": lambda suit: _suit_color(suit) == "R",
        "int": lambda v: int(v),
        "holderOf": lambda cid: _holder_of(state, cid),
        "hand": lambda s: list(state.zones.cards_of("hand", int(s))),
        "handCount": lambda s: len(state.zones.cards_of("hand", int(s))),
        "zone": lambda zid, owner=None: list(
            state.zones.cards_of(zid, int(owner) if owner is not None else None)
        ),
        "zoneCount": lambda zid, owner=None: len(
            state.zones.cards_of(zid, int(owner) if owner is not None else None)
        ),
        "stockCount": lambda: len(state.zones.get("stock").cards),
        "dealtHands": lambda: [
            list(state.zones.cards_of("hand", s)) for s in range(state.num_seats)
        ],
        "playedBy": lambda s: [c for seat, c in state.trick if seat == int(s)],
        "tricksWon": lambda t: _tricks_won(state, int(t)),
        "winner": lambda: state.mech.get("winner"),
        "loser": lambda: state.mech.get("loser"),
        "foundations": lambda: _foundations_cards(state),
        "lastDealt": lambda: _last_dealt(state),
        "nextActive": lambda s: int(s),
        "top": lambda zid, owner=None: (
            state.zones.get(zid, None).cards[-1] if state.zones.get(zid, None).cards else None
        ),
        "sum": lambda *vals: sum(int(v) for v in vals),
        "max": lambda *vals: max(vals),
        "contains": lambda lst, v: v in lst,
        "count": lambda lst: len(lst),
    }
    return state, EvalContext(lookup=lookup, functions=functions)


def _left(state: GameState) -> Any:
    rotation = state.ruleset.get("setup", {}).get("dealerRotation", "left")

    def fn(seat: Any, n: int = 1) -> int:
        step = n % state.num_seats
        if rotation == "right":
            step = -step
        return (int(seat) + step) % state.num_seats

    return fn


def _partner(state: GameState) -> Any:
    def fn(seat: Any) -> int:
        if state.num_teams == state.num_seats:
            return int(seat)  # no teams: everyone is their own partner
        return (int(seat) + state.num_seats // 2) % state.num_seats

    return fn


def _opponents(state: GameState) -> Any:
    def fn(seat: Any) -> list[int]:
        s = int(seat)
        if state.num_teams == state.num_seats:
            return [i for i in range(state.num_seats) if i != s]
        my_team = s % state.num_teams
        return [i for i in range(state.num_seats) if i % state.num_teams != my_team]

    return fn


def _holder_of(state: GameState, cid: str) -> Seat:
    for s in range(state.num_seats):
        if cid in state.zones.cards_of("hand", s):
            return s
    raise ValueError(f"card {cid} is in no hand")


def _tricks_won(state: GameState, team: Team) -> int:
    value = state.vars["team"].get("tricksWon", {}).get(team, 0)
    return int(value) if value is not None else 0


def _foundations_cards(state: GameState) -> list[Card]:
    out: list[Card] = []
    owner = 0
    while True:
        z = state.zones.get("foundation", owner)
        if not z.cards and owner > 0:
            break
        out.extend(z.cards)
        owner += 1
        if owner > 16:
            break
    return out


def _last_dealt(state: GameState) -> Card | None:
    return state.mech.get("lastDealt")


class _VarView:
    """Resolves match.x / deal.x / seat.x / team.x reads (and [key] indexing)."""

    def __init__(self, state: GameState, prefix: str) -> None:
        self._state = state
        self._prefix = prefix

    def __getitem__(self, key: Any) -> Any:
        state = self._state
        if self._prefix in ("match", "deal"):
            scope = "match" if self._prefix == "match" else "deal"
            table = state.vars[scope].get(str(key), {})
            return table.get(0)
        scope = "seat" if self._prefix == "seat" else "team"
        table = state.vars[scope].get(str(key), {})
        return _Indexable(table)

    def __getattr__(self, name: str) -> Any:
        state = self._state
        if self._prefix in ("match", "deal"):
            scope = "match" if self._prefix == "match" else "deal"
            table = state.vars[scope].get(name, {})
            return _Single(table.get(0))
        scope = "seat" if self._prefix == "seat" else "team"
        table = state.vars[scope].get(name, {})
        return _Indexable(table)

    def __call__(self, key: Any) -> Any:
        return self[key]


class _Indexable:
    def __init__(self, table: Mapping[Any, Any]) -> None:
        self._table = table

    def __getitem__(self, key: Any) -> Any:
        return self._table.get(int(key))

    def __call__(self, key: Any) -> Any:
        return self._table.get(int(key))


class _Single:
    def __init__(self, value: Any) -> None:
        self._value = value

    def __call__(self) -> Any:
        return self._value

    def __bool__(self) -> bool:
        return bool(self._value is not None and self._value is not False)

    def __eq__(self, other: Any) -> bool:
        return bool(self._value == other)


class _TrickView:
    def __init__(self, state: GameState) -> None:
        self._state = state

    @property
    def number(self) -> int:
        return self._state.trick_number

    @property
    def winner(self) -> Any:
        return self._state.mech.get("trick_winner")

    def sum(self, *args: Any) -> int:
        raise NotImplementedError("trick.sum needs the cardValue def; handled by engine")


def shuffle_rng(state: GameState) -> random.Random:
    """Rebuild the seeded RNG from the state's recorded rng_state."""
    r = random.Random()
    if state.rng_state:
        r.setstate(state.rng_state)
    return r


def advance_rng(state: GameState, rng: random.Random) -> GameState:
    return replace(state, rng_state=rng.getstate())
