"""Sevens (layout.turn): build suit rows on a shared layout.

SEV-1.1: standard 52-card pack, dealt evenly to the seats.
SEV-2.1: a card is legal if it is a seven (starting its suit's row) or
         next in sequence, up or down, to a same-suit card already on the
         layout. Cards are placed on a shared face-up layout zone.
SEV-3.1: clockwise turn order; a seat with no legal card passes.
SEV-4.1: first empty hand ends the deal (winners ranked by hand size,
         ascending(handCount) — fewer cards left is better).
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .engine import applier, handler
from .state import Card, GameState

_MECH = "layout.turn"


def _rank_of(card: Card) -> str:
    return card[:2] if card.startswith("10") else card[0]


def _rank_value(card: Card) -> int:
    order = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
    return order.index(_rank_of(card))


def _suit(card: Card) -> str:
    return card[-1]


def layout_enter(state: GameState) -> GameState:
    """layout.turn starts with the current turn seat."""
    turn = int(state.mech.get("turn", 0))
    return replace(state, mech={**state.mech, "layout_turn": turn})


def layout_done(state: GameState) -> bool:
    """endDealWhen: handEmpty — a seat with no cards ends the deal (SEV-4.1)."""
    return any(not state.zones.cards_of("hand", s) for s in range(int(state.num_seats)))


def layout_moves(state: GameState) -> list[dict[str, Any]]:
    turn = int(state.mech.get("layout_turn", 0))
    hand = state.zones.cards_of("hand", turn)
    layout = set(state.zones.cards_of("layout", None))
    suits_on_layout = {_suit(c) for c in layout}
    moves: list[dict[str, Any]] = []
    for card in hand:
        suit = _suit(card)
        value = _rank_value(card)
        if value == 5:
            moves.append({"seat": turn, "play": str(card)})  # seven starts a row
        elif suit in suits_on_layout:
            row = sorted(_rank_value(c) for c in layout if _suit(c) == suit)
            if value == row[0] - 1 or value == row[-1] + 1:
                moves.append({"seat": turn, "play": str(card)})  # SEV-2.1
    if not moves:
        moves = [{"seat": turn, "call": "pass"}]  # cannotPlay → pass (SEV-3.1)
    return moves


def legal_layout_moves(state: GameState, _phase: dict[str, Any]) -> list[dict[str, Any]]:
    return layout_moves(state)


handler(_MECH)(legal_layout_moves)


def layout_apply(state: GameState, move: dict[str, Any]) -> GameState:
    seat = int(move["seat"])
    card = Card(str(move["play"])) if move.get("play") else None
    if card is None:
        log = (*state.log, {"event": "pass", "seat": seat})
        state = replace(state, log=log)
    else:
        hand = state.zones.get("hand", seat)
        layout_zone = state.zones.get("layout", None)
        zones = state.zones.put("hand", seat, hand.remove_all((card,)))
        zones = zones.put("layout", None, layout_zone.extend((card,)))
        log = (*state.log, {"event": "play", "seat": seat, "card": str(card)})
        state = replace(state, zones=zones, log=log)
    turn = (seat + 1) % int(state.num_seats)  # clockwise (SEV-3.1)
    return replace(state, mech={**state.mech, "layout_turn": turn})


def apply_layout_move(state: GameState, move: dict[str, Any], _phase: dict[str, Any]) -> GameState:
    return layout_apply(state, move)


applier(_MECH)(apply_layout_move)
