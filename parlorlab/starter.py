"""reveal.starter: cut a starter card from the stock (cribage's turn card)."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .engine import applier, handler
from .trick import _load_defs


def _params(state: Any) -> dict[str, Any]:
    from .engine import _current_phase

    params: dict[str, Any] = _current_phase(state).get("params", {})
    return params


def _cut_by(state: Any) -> int:
    params = _params(state)
    expr = params.get("cutBy", "dealer")
    state, ctx = build_ctx_pair(state)
    from .expr import evaluate_source

    return int(evaluate_source(str(expr), ctx))


def build_ctx_pair(state: Any) -> tuple[Any, Any]:
    from .context import build_ctx

    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    return state, ctx


def legal_starter_moves(state: Any, phase: dict[str, Any]) -> list[dict[str, Any]]:
    """A cut has no choices for a reference player: one no-choice move."""
    if state.mech.get("starter_done"):
        return []
    return [{"cut": True}]


def apply_starter_move(state: Any, move: dict[str, Any], rng: Any) -> Any:
    params = _params(state)
    depth = int(params.get("minCutDepth", 4))
    stock = state.zones.get(params.get("from", "stock"), None)
    if len(stock.cards) <= depth:
        depth = max(0, len(stock.cards) - 1)
    cut = len(stock.cards) - depth  # take from the middle of the deck
    card = stock.cards[cut]
    zones = state.zones
    remaining = list(stock.cards)
    remaining.pop(cut)
    zones = zones.put(
        params.get("from", "stock"), None, type(stock)(tuple(remaining), (False,) * len(remaining))
    )
    to_zone = params.get("to", "starter")
    zones = zones.put(to_zone, None, zones.get(to_zone, None).add(card, True))
    state = replace(state, zones=zones, mech={**state.mech, "starter_done": True})
    state = replace(state, log=state.log + ({"event": "starter", "card": card},))
    return state


def starter_card(state: Any) -> str | None:
    cards = state.zones.cards_of("starter", None)
    return cards[0] if cards else None


handler("reveal.starter")(legal_starter_moves)
applier("reveal.starter")(apply_starter_move)
