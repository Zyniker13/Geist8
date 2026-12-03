"""Expression context: resolves names and builtin functions against GameState."""

from __future__ import annotations

import random
from dataclasses import replace
from typing import Any

from .expr import EvalContext, _VarView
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
            return _VarView(state, "options")
        if name == "match":
            return _VarView(state, "match")
        if name == "deal":
            return _DealView(state)
        if name in ("seat", "team"):
            return _VarView(state, name)
        if name == "trick":
            return _TrickView(state)
        raise KeyError(f"unknown name {name!r}")

    functions: dict[str, Any] = {
        "seats": lambda: list(range(state.num_seats)),
        "teams": lambda: list(range(state.num_teams)),
        "left": _left(state),
        "partner": _partner(state),
        "team": lambda s: int(s) % state.num_teams if s is not None else 0,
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


def _holder_of(state: GameState, cid: str) -> Seat | None:
    for s in range(state.num_seats):
        if cid in state.zones.cards_of("hand", s):
            return s
    return None  # card is not in any hand (played or taken)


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


class _DealView:
    """deal.x reads: resolve the var's true storage scope, plus deal.index."""

    def __init__(self, state: Any) -> None:
        self._state = state

    def read(self, name: str) -> Any:
        if name == "index":
            return self._state.deal_index
        return _read_var(self._state, name)

    @property
    def index(self) -> int:
        value: int = int(self._state.deal_index)
        return value

    def __getitem__(self, key: Any) -> Any:
        return self.read(str(key))


def _read_var(state: Any, name: str) -> Any:
    """Read var `name` honoring its declared scope.

    Single-instance vars (match/deal scope) read as the scalar; per-seat/team
    vars read as the key->value table so `x[s]` indexing works.
    """
    scope = state.var_scope.get(name, "match")
    table = state.vars[scope].get(name, {})
    if scope in ("match", "deal"):
        return table.get(0)
    return table


class _TrickView:
    def __init__(self, state: GameState) -> None:
        self._state = state

    def read(self, name: str) -> Any:
        if name == "number":
            return self._state.trick_number
        if name == "winner":
            return self._state.mech.get("trick_winner")
        raise ValueError(f"unknown trick member {name!r}")

    @property
    def number(self) -> int:
        return self._state.trick_number

    @property
    def winner(self) -> Any:
        return self._state.mech.get("trick_winner")


def shuffle_rng(state: GameState) -> random.Random:
    """Rebuild the seeded RNG from the state's recorded rng_state."""
    r = random.Random()
    if state.rng_state:
        r.setstate(state.rng_state)
    return r


def advance_rng(state: GameState, rng: random.Random) -> GameState:
    return replace(state, rng_state=rng.getstate())
