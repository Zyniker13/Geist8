"""exchange.kitty: the dealer takes the upcard and discards (euchre)."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .context import build_ctx
from .engine import applier, handler
from .expr import evaluate_source


def _params(state: Any) -> dict[str, Any]:
    from .engine import _current_phase

    result: dict[str, Any] = _current_phase(state).get("params", {})
    return result


def _seat_of(state: Any, expr: Any) -> int:
    state, ctx = build_ctx(state)
    return int(evaluate_source(str(expr), ctx))


def legal_kitty_moves(state: Any, phase: dict[str, Any]) -> list[dict[str, Any]]:
    params = phase.get("params", {})
    seat = _seat_of(state, params.get("seat", "dealer"))
    take = params.get("take", "upcard")
    hand = list(state.zones.cards_of("hand", seat))
    picked = list(state.zones.cards_of(take, None))
    if not picked:
        return []
    return [{"seat": seat, "pick": picked[0], "discard": c} for c in hand]


def apply_kitty_move(state: Any, move: dict[str, Any], rng: Any) -> Any:
    params = _params(state)
    seat = int(move["seat"])
    pick = str(move["pick"])
    discard = str(move["discard"])
    take = params.get("take", "upcard")
    to = params.get("discardTo", "discard")
    zones = state.zones
    zones = zones.put(take, None, zones.get(take, None).remove_all((pick,)))
    zones = zones.put("hand", seat, zones.get("hand", seat).remove_all((discard,)))
    zones = zones.put("hand", seat, zones.get("hand", seat).add(pick, True))
    zones = zones.put(to, None, zones.get(to, None).add(discard, True))
    state = replace(state, zones=zones)
    state = replace(
        state,
        log=state.log + ({"event": "pickup", "seat": seat, "pick": pick, "discard": discard},),
    )
    return state


def kitty_done(state: Any) -> bool:
    return True  # one move completes the exchange


handler("exchange.kitty")(legal_kitty_moves)
applier("exchange.kitty")(apply_kitty_move)
