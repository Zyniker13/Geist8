"""fishing.turn: go-fish style ask-and-draw turns.

On your turn you ask one other player for a rank you already hold. If they
hold it they hand over all of it and you go again; if not you draw one from
the stock (asking again immediately if the drawn card is the asked rank).
Four of a kind is set aside as a set at every opportunity and a hand below
the refill size tops up from the stock. The deal ends when the stock is
empty or every set has been made. go-fish.standard is the catalogue's only
user so far.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .engine import applier, handler
from .state import Card, GameState

# mech keys: fish_turn (seat asking), fish_asked (rank or None),
# fish_done (deal finished).


def _params(state: GameState) -> dict[str, Any]:
    from .engine import _current_phase

    params: dict[str, Any] = _current_phase(state).get("params", {})
    return params


def _rank_of(card: Card) -> str:
    return card[:2] if card.startswith("10") else card[0]


def _sets_of_rank(seat: int, rank: str, state: GameState) -> bool:
    return any(_rank_of(c) == rank for c in state.zones.cards_of("sets", seat))


def on_phase_enter(state: GameState) -> GameState:
    return replace(
        state, mech={**state.mech, "fish_turn": state.mech.get("fish_turn", 0), "fish_asked": None}
    )


def _askable_ranks(state: GameState, seat: int, params: dict[str, Any]) -> list[str]:
    hand = tuple(state.zones.cards_of("hand", seat))
    ranks: list[str] = []
    for c in sorted(hand):
        r = _rank_of(c)
        if r not in ranks and not _sets_of_rank(seat, r, state):
            ranks.append(r)
    return ranks


def legal_moves(state: GameState, _phase: dict[str, Any]) -> list[dict[str, Any]]:
    params = _params(state)
    seat = int(state.mech.get("fish_turn", 0))
    asked = state.mech.get("fish_asked")
    if asked is None:
        # Ask any other player for a rank you hold (GF-2.1).
        moves: list[dict[str, Any]] = []
        for r in _askable_ranks(state, seat, params):
            for other in range(int(state.num_seats)):
                if other != seat:
                    moves.append({"seat": seat, "ask": r, "of": other})
        return moves or [{"seat": seat, "call": "pass"}]
    target = int(asked["of"])
    rank = str(asked["rank"])
    thand = tuple(state.zones.cards_of("hand", target))
    if any(_rank_of(c) == rank for c in thand):
        # Hit: they give you all of it (GF-2.2).
        cards = tuple(c for c in thand if _rank_of(c) == rank)
        return [{"seat": seat, "takeFrom": target, "rank": rank, "cards": list(cards)}]
    # Miss: go fish, draw one from the stock (GF-2.3).
    return [{"seat": seat, "draw": 1}]


def _lay_sets(state: GameState, seat: int, params: dict[str, Any]) -> GameState:
    """Move every completed four-of-a-kind from hand to the sets zone."""
    counts: dict[str, list[Card]] = {}
    for c in state.zones.cards_of("hand", seat):
        counts.setdefault(_rank_of(c), []).append(c)
    for rank, cards in counts.items():
        if len(cards) >= 4 and params.get("setAside", {}).get("fourOfAKind"):
            four = tuple(cards[:4])
            hand = state.zones.get("hand", seat)
            sets = state.zones.get("sets", seat)
            zones = state.zones.put("hand", seat, hand.remove_all(four))
            zones = zones.put("sets", seat, sets.extend(four))
            state = replace(state, zones=zones)
            seat_sets = dict(state.vars["seat"].get("sets", {}))
            seat_sets[seat] = int(seat_sets.get(seat, 0)) + 1
            seat_vars = dict(state.vars["seat"])
            seat_vars["sets"] = seat_sets
            vars_ = dict(state.vars)
            vars_["seat"] = seat_vars
            state = replace(state, vars=vars_)
            state = replace(state, log=state.log + ({"event": "set", "seat": seat, "rank": rank},))
    return state


def _refill(state: GameState, seat: int, params: dict[str, Any]) -> GameState:
    refill = params.get("refill") or {}
    src = refill.get("to", "")
    if not str(src).startswith("options."):
        return state
    target = int(state.options.get(str(src).split(".", 1)[1], 0) or 0)
    while len(state.zones.cards_of("hand", seat)) < target:
        stock = state.zones.get("stock", None)
        if not stock.cards:
            break
        card = stock.cards[0]
        zones = state.zones.put("stock", None, stock.remove_all((card,)))
        zones = zones.put("hand", seat, zones.get("hand", seat).add(card))
        state = replace(state, zones=zones)
    return state


def apply_move(state: GameState, move: dict[str, Any], rng: Any) -> GameState:
    params = _params(state)
    seat = int(move["seat"])
    if move.get("call") == "pass":
        state = replace(
            state,
            mech={**state.mech, "fish_turn": (seat + 1) % state.num_seats, "fish_asked": None},
        )
        return replace(state, log=state.log + ({"event": "pass", "seat": seat},))
    asked = state.mech.get("fish_asked")
    if asked is None:
        state = replace(
            state,
            mech={**state.mech, "fish_asked": {"rank": str(move["ask"]), "of": int(move["of"])}},
        )
        return replace(
            state,
            log=state.log
            + ({"event": "ask", "seat": seat, "rank": str(move["ask"]), "of": int(move["of"])},),
        )
    rank = str(asked["rank"])
    target = int(asked["of"])
    nxt = (seat + 1) % state.num_seats
    if move.get("takeFrom") is not None:
        cards = tuple(str(c) for c in move.get("cards", ()))
        thand = state.zones.get("hand", target)
        zones = state.zones.put("hand", target, thand.remove_all(cards))
        zones = zones.put("hand", seat, zones.get("hand", seat).extend(cards))
        state = replace(state, zones=zones)
        state = _lay_sets(state, seat, params)
        state = _refill(state, target, params)
        state = _refill(state, seat, params)
        state = replace(
            state,
            log=state.log + ({"event": "take", "seat": seat, "rank": rank, "count": len(cards)},),
        )
        return state  # go again (GF-2.2)
    # Miss: draw one from the stock.
    stock = state.zones.get("stock", None)
    if stock.cards:
        card = stock.cards[0]
        zones = state.zones.put("stock", None, stock.remove_all((card,)))
        zones = zones.put("hand", seat, zones.get("hand", seat).add(card))
        state = replace(state, zones=zones)
        state = _lay_sets(state, seat, params)
        state = _refill(state, seat, params)
        state = replace(state, log=state.log + ({"event": "draw", "seat": seat, "card": card},))
        if _rank_of(card) == rank:
            return state  # go again if the drawn card is the asked rank
    state = replace(state, mech={**state.mech, "fish_turn": nxt, "fish_asked": None})
    return state


def fishing_done(state: GameState) -> bool:
    params = _params(state)
    when = str(params.get("endDealWhen", "stockEmptyOrAllSets"))
    stock_empty = not state.zones.cards_of("stock", None)
    sets_made = sum(len(state.zones.cards_of("sets", s)) // 4 for s in range(int(state.num_seats)))
    if when == "stockEmptyOrAllSets":
        return stock_empty or sets_made >= 13
    if when == "stockEmpty":
        return stock_empty
    return False


handler("fishing.turn")(legal_moves)
applier("fishing.turn")(apply_move)
