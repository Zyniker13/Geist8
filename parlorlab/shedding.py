"""shedding.turn: crazy-eights style turn loop (draw from stock, play to
a shared discard pile, wild ranks change the required suit)."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .context import build_ctx
from .engine import applier, handler
from .expr import evaluate_source
from .trick import _load_defs

_EIGHT = "8"


def _rank(card: str) -> str:
    return card[:2] if card.startswith("10") else card[0]


def _suit(card: str) -> str:
    return card[-1]


def _turn_owner(state: Any) -> int:
    """The seat whose turn it is, from mech (initialised on phase enter)."""
    return int(state.mech.get("shed_turn", 0))


def on_phase_enter(state: Any) -> Any:
    """Start the shed loop: first player is the seat left of the dealer."""
    params = state.ruleset["phases"][state.phase_index].get("params", {})
    expr = params.get("firstPlayer", "left(dealer, 1)")
    state2, ctx = build_ctx(state)
    _load_defs(state2, ctx)
    first = int(evaluate_source(str(expr), ctx))
    return replace(state, mech={**state.mech, "shed_turn": first})


def _top_discard(state: Any) -> str | None:
    cards = state.zones.cards_of("discard", None)
    return cards[-1] if cards else None


def _required_suit(state: Any) -> str:
    """The suit to match: an explicit wild choice, else the top card's suit."""
    chosen = state.mech.get("shed_suit")
    if chosen:
        return str(chosen)
    top = _top_discard(state)
    return _suit(top) if top else ""


def _matches(top: str, card: str, required_suit: str) -> bool:
    return _rank(card) == _rank(top) or _suit(card) == required_suit


def legal_shed_moves(state: Any, phase: dict[str, Any]) -> list[dict[str, Any]]:
    params = phase.get("params", {})
    seat = _turn_owner(state)
    hand = list(state.zones.cards_of("hand", seat))
    top = _top_discard(state)
    wild_rank = params.get("wild", {}).get("rank")
    moves: list[dict[str, Any]] = []
    if top is not None:
        req = _required_suit(state)
        for card in hand:
            if wild_rank is not None and _rank(card) == wild_rank:
                # An eight is always legal; name each suit (CE-2.2).
                suits = sorted({_suit(c) for c in hand if _suit(c)})
                for s in suits:
                    moves.append({"seat": seat, "play": card, "suit": s})
            elif _matches(top, card, req):
                moves.append({"seat": seat, "play": card})
    if not moves:
        draw = params.get("draw", {})
        count = int(draw.get("count", 1))
        if params.get("cannotPlay", {}).get("drawThenPlay"):
            moves.append({"seat": seat, "call": "draw", "count": count})
        else:
            moves.append({"seat": seat, "call": "pass"})
    return moves


def apply_shed_move(state: Any, move: dict[str, Any], rng: Any) -> Any:
    from .engine import _current_phase

    phase = _current_phase(state)
    params = phase.get("params", {})
    seat = int(move["seat"])
    state = replace(state, log=state.log + ({"event": "turn", "seat": seat},))
    if move.get("call") == "draw":
        draw = params.get("draw", {})
        count = int(draw.get("count", 1))
        stock_from = str(draw.get("from", "stock"))
        hand = state.zones.get("hand", seat)
        stock = state.zones.get(stock_from, None)
        taken: list[str] = []
        if not stock.cards and params.get("draw", {}).get("recycle", True):
            # Stock exhausted: rebuild it from the discard pile except the top
            # card (the standard Crazy Eights rule), shuffled deterministically.
            disc = state.zones.get("discard", None)
            if len(disc.cards) > 1:
                rest = tuple(disc.cards[:-1])
                order = list(rest)
                rng.shuffle(order)
                zones = state.zones
                zones = zones.put(
                    stock_from,
                    None,
                    zones.get(stock_from, None).extend(tuple(order), face_up=False),
                )
                zones = zones.put(
                    "discard", None, type(disc)(cards=(disc.cards[-1],), faces=(True,))
                )
                state = replace(state, zones=zones)
                state = replace(
                    state,
                    log=state.log + ({"event": "recycle", "count": len(order), "seat": seat},),
                )
                stock = state.zones.get(stock_from, None)
        for _ in range(count):
            if not stock.cards:
                break
            taken.append(stock.cards[-1])
            stock = type(stock)(stock.cards[:-1])
        zones = state.zones.put(stock_from, None, stock)
        zones = zones.put("hand", seat, hand.extend(tuple(taken)))
        state = replace(state, zones=zones)
        state = replace(
            state,
            log=state.log + ({"event": "draw", "seat": seat, "count": len(taken)},),
        )
        # CE-2.3: after drawing you may play the card you drew (still only a
        # legal card). Represent as normal legal moves next turn; the engine
        # stays in phase.
        return state
    if move.get("call") == "pass":
        return state
    card = str(move["play"])
    zones = state.zones
    zones = zones.put("discard", None, zones.get("discard", None).add(card, True))
    zones = zones.put("hand", seat, zones.get("hand", seat).remove_all((card,)))
    state = replace(state, zones=zones)
    wild = params.get("wild", {})
    if wild.get("changesSuit") and _rank(card) == wild.get("rank", _EIGHT):
        state = replace(state, mech={**state.mech, "shed_suit": move.get("suit")})
        state = replace(
            state,
            log=state.log + ({"event": "suit", "seat": seat, "suit": move.get("suit")},),
        )
    else:
        state = replace(state, mech={**state.mech, "shed_suit": None})
    state = replace(
        state,
        log=state.log + ({"event": "play", "seat": seat, "card": card},),
    )
    # Turn order: left of the current seat.
    n = int(state.num_seats)
    state = replace(state, mech={**state.mech, "shed_turn": (seat + 1) % n})
    return state


def shed_done(state: Any) -> bool:
    """The deal ends when any seat's hand is empty (endDealWhen: handEmpty)."""
    from .engine import _current_phase

    phase = _current_phase(state)
    params = phase.get("params", {})
    when = str(params.get("endDealWhen", "handEmpty"))
    if when != "handEmpty":
        return False
    return any(len(state.zones.cards_of("hand", s)) == 0 for s in range(int(state.num_seats)))


handler("shedding.turn")(legal_shed_moves)
applier("shedding.turn")(apply_shed_move)
