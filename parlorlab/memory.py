"""memory.turn: concentration-style pair matching.

On a turn a seat flips `flip.count` cards from the shared grid face up
(CC-2.1). If their ranks match, the pair moves to that seat's `taken`
zone and the seat goes again (CC-2.2); otherwise both cards flip back and
the turn passes (CC-2.3). The game ends when the grid is empty
(endGameWhen: gridEmpty, CC-3.1); most pairs wins.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .engine import applier, handler
from .state import Card, GameState


def _params(state: GameState) -> dict[str, Any]:
    from .engine import _current_phase

    params: dict[str, Any] = _current_phase(state).get("params", {})
    return params


def _rank_of(card: Card) -> str:
    return card[:2] if card.startswith("10") else card[0]


def mem_enter(state: GameState) -> GameState:
    return replace(
        state,
        mech={
            **state.mech,
            "mem_turn": 0,
            "mem_flipped": [],
            "mem_streak": 0,
        },
    )


def mem_done(state: GameState) -> bool:
    if str(_params(state).get("endGameWhen", "gridEmpty")) != "gridEmpty":
        return False
    return not state.zones.cards_of("grid", None)


def mem_moves(state: GameState, _phase: dict[str, Any]) -> list[dict[str, Any]]:
    flipped = list(state.mech.get("mem_flipped", []))
    if len(flipped) >= int(_params(state).get("flip", {}).get("count", 2)):
        return []  # resolution is automatic
    zone = state.zones.get("grid", None)
    face_down = sorted(c for c, f in zip(zone.cards, zone.faces, strict=False) if not f)
    if not face_down:
        # The grid was dealt face up (no flip state to track): treat every
        # card as flippable and let matches consume them.
        face_down = sorted(zone.cards)
    already = set(state.mech.get("mem_flipped", []))
    face_down = [c for c in face_down if c not in already]
    return [{"seat": int(state.mech.get("mem_turn", 0)), "flip": c} for c in face_down[:1]]


def mem_apply(state: GameState, move: dict[str, Any], _rng: Any) -> GameState:
    seat = int(move["seat"])
    card = str(move["flip"])
    flipped = list(state.mech.get("mem_flipped", [])) + [card]
    state = replace(state, mech={**state.mech, "mem_flipped": flipped})
    need = int(_params(state).get("flip", {}).get("count", 2))
    if len(flipped) < need:
        return replace(state, log=state.log + ({"event": "flip", "seat": seat, "card": card},))
    ranks = [_rank_of(c) for c in flipped]
    if len(set(ranks)) == 1:
        # Match: take the pair and go again (CC-2.2).
        zones = state.zones.put(
            "grid", None, state.zones.get("grid", None).remove_all(tuple(flipped))
        )
        zones = zones.put("taken", seat, state.zones.get("taken", seat).extend(tuple(flipped)))
        state = replace(
            state,
            zones=zones,
            mech={
                **state.mech,
                "mem_flipped": [],
                "mem_streak": int(state.mech.get("mem_streak", 0)) + 1,
            },
        )
        return replace(state, log=state.log + ({"event": "match", "seat": seat},))
    # No match: flip back, pass the turn (CC-2.3).
    nxt = (seat + 1) % state.num_seats
    state = replace(state, mech={**state.mech, "mem_flipped": [], "mem_turn": nxt, "mem_streak": 0})
    return replace(state, log=state.log + ({"event": "noMatch", "seat": seat, "cards": flipped},))


handler("memory.turn")(mem_moves)
applier("memory.turn")(mem_apply)
