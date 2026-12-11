"""pile.adding: the Ninety-Nine adding game's running pile (decision 0026).

The pile's total is a mutable, non-monotonic variable, not a sum:

- a plain card (2..8, J, Q) adds its pip value (J/Q = 10);
- an ACE adds 1 or 11, at the player's choice (the move carries `choice`);
- a TEN adds or subtracts 10, at the player's choice;
- a NINE changes nothing;
- a FOUR changes nothing and REVERSES the direction of play;
- a KING sets the total to 99.

A seat with no playable card (nothing keeps the total within 0..99) lays
down its hand and loses one penny; a seat with no pennies drops out of the
match. The hand ends when every active seat has laid down; the match runs
over repeated hands until one seat holds all the pennies. After each play
the seat draws the top of the stock (the hand size stays 3); when the stock
is empty the pile is shuffled into a new stock (the total is unchanged).
"""

from __future__ import annotations

import random
from dataclasses import replace
from typing import Any

from .engine import applier, handler

LIMIT = 99


def _rank(card: str) -> str:
    return card[:2] if card[:2] == "10" else card[0]


def _pip(card: str) -> int:
    r = _rank(card)
    if r in ("J", "Q", "K"):
        return 10
    if r == "A":
        return 1
    return int(r)


def _pile_mech(state: Any) -> dict[str, Any]:
    return dict(state.mech.get("pile", {}))


def _active_seats(state: Any) -> list[int]:
    """Seats still in the match: pennies > 0 and not laid down this hand."""
    laid = state.mech.get("pile", {}).get("laid", {})
    out = []
    for s in range(state.num_seats):
        pennies = state.vars["seat"].get("pennies", {}).get(s, 0)
        if pennies > 0 and not laid.get(s):
            out.append(s)
    return out


def _next_turn(state: Any, frm: int) -> int:
    """The next active seat in the current direction (skipping laid/down-out)."""
    direction = int(state.mech.get("pile", {}).get("direction", 1))
    active = _active_seats(state)
    if not active:
        return frm
    n = state.num_seats
    for step in range(1, n + 1):
        cand = (frm + direction * step) % n
        if cand in active:
            return int(cand)
    return frm


def _choices(card: str, total: int) -> list[int]:
    """The playable resulting totals for `card` at `total` (0..99 only)."""
    r = _rank(card)
    if r == "K":
        return [LIMIT]
    if r in ("9", "4"):
        return [total]
    if r == "A":
        return [t for t in (total + 1, total + 11) if 0 <= t <= LIMIT]
    if r == "10":
        return [t for t in (total + 10, total - 10) if 0 <= t <= LIMIT]
    t = total + _pip(card)
    return [t] if 0 <= t <= LIMIT else []


def legal_adding_moves(state: Any, phase: dict[str, Any]) -> list[dict[str, Any]]:
    pile = _pile_mech(state)
    if pile.get("done"):
        return []
    if not _active_seats(state):
        # Every seat has laid down or dropped out this hand: the hand is over.
        return []
    turn = int(pile.get("turn", state.dealer))
    if turn not in _active_seats(state):
        # The turn sits on a seat that is out: pass it on.
        return []
    total = int(pile.get("total", 0))
    hand = list(state.zones.cards_of("hand", turn))
    moves: list[dict[str, Any]] = []
    playable = False
    for card in hand:
        for choice_total in _choices(card, total):
            playable = True
            moves.append({"seat": turn, "play": card, "total": choice_total})
    if not playable:
        moves.append({"seat": turn, "layDown": True})
    return moves


def apply_adding_move(state: Any, move: dict[str, Any], rng: Any) -> Any:
    pile = _pile_mech(state)
    seat = int(move["seat"])
    if move.get("layDown"):
        laid = dict(pile.get("laid", {}))
        laid[seat] = True
        pennies = dict(state.vars["seat"].get("pennies", {}))
        pennies[seat] = int(pennies.get(seat, 0)) - 1
        vars_ = dict(state.vars)
        vars_["seat"] = {**vars_["seat"], "pennies": pennies}
        pile = {**pile, "laid": laid, "turn": _next_turn(state, seat)}
        state = replace(state, vars=vars_, mech={**state.mech, "pile": pile})
        state = replace(state, log=state.log + ({"event": "layDown", "seat": seat},))
        if not _active_seats(state):
            state = replace(state, mech={**state.mech, "pile": {**pile, "done": True}})
        return state
    card = str(move["play"])
    new_total = int(move["total"])
    r = _rank(card)
    zones = state.zones
    hand = zones.get("hand", seat).remove_all((card,))
    zones = zones.put("hand", seat, hand)
    zones = zones.put("pile", None, zones.get("pile", None).add(card, True))
    state = replace(state, zones=zones)
    # Draw the top of the stock (hand size stays 3); reshuffle when empty.
    stock = state.zones.get("stock", None)
    if len(stock.cards) == 0:
        pile_cards = list(state.zones.get("pile", None).cards)
        # The pile IS the discard: shuffle it all into a new stock and CLEAR
        # the pile (the total is unchanged). Leaving the pile in place would
        # duplicate every pile card (conservation drift).
        shuffled = list(pile_cards)
        random.Random(rng.getrandbits(32)).shuffle(shuffled)
        zones = state.zones
        zones = zones.put(
            "stock", None, type(stock)(tuple(shuffled), tuple(False for _ in shuffled))
        )
        zones = zones.put("pile", None, type(zones.get("pile", None))((), ()))
        state = replace(state, zones=zones)
        stock = state.zones.get("stock", None)
    if len(stock.cards) > 0:
        source, drawn = stock.take_top(1)
        zones = state.zones
        zones = zones.put("stock", None, source)
        zones = zones.put("hand", seat, zones.get("hand", seat).extend(drawn, True))
        state = replace(state, zones=zones)
    direction = int(pile.get("direction", 1))
    if r == "4":
        direction = -direction
    pile = {
        **pile,
        "total": new_total,
        "direction": direction,
        "turn": _next_turn(state, seat),
    }
    state = replace(state, mech={**state.mech, "pile": pile})
    state = replace(
        state,
        log=state.log + ({"event": "pilePlay", "seat": seat, "card": card, "total": new_total},),
    )
    if not _active_seats(state):
        state = replace(state, mech={**state.mech, "pile": {**pile, "done": True}})
    return state


def adding_done(state: Any) -> bool:
    """The hand ends when every active seat has laid down OR dropped out.

    A seat with no pennies is no longer active, so once the active set is
    empty the hand is over and the engine advances to the next deal (or the
    match ends when one seat holds all the pennies).
    """
    pile = state.mech.get("pile", {})
    if pile.get("done"):
        return True
    return not _active_seats(state)


def on_phase_enter(state: Any) -> Any:
    """Initialize the pile: total 0, direction clockwise, the dealer's left starts."""
    start = (state.dealer + 1) % state.num_seats
    zones = state.zones
    zones = zones.put("pile", None, type(zones.get("pile", None))((), ()))
    return replace(
        state,
        zones=zones,
        mech={
            **state.mech,
            "pile": {"total": 0, "direction": 1, "turn": start, "laid": {}, "done": False},
        },
    )


handler("pile.adding")(legal_adding_moves)
applier("pile.adding")(apply_adding_move)
