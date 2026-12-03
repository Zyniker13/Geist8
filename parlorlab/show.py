"""show: sequential hand reveals, each scored by a helper and awarded."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .context import build_ctx
from .effects import _assign
from .engine import applier, handler
from .expr import evaluate_source
from .trick import _load_defs


def _params(state: Any) -> dict[str, Any]:
    from .engine import _current_phase

    params: dict[str, Any] = _current_phase(state).get("params", {})
    return params


def _step_awardee(state: Any, step: dict[str, Any], ctx: Any) -> int:
    """Resolve a step's award to a seat index."""
    award = step.get("award", "dealer")
    if award == "dealer":
        dealer_value: Any = ctx.lookup("dealer")
        return int(dealer_value)
    if str(award).startswith("pone"):
        pone = ctx.functions.get("pone")
        value = pone() if callable(pone) else (int(ctx.lookup("dealer")) + 1)
        seat_index: int = int(value) % state.num_seats
        return seat_index
    value2: Any = evaluate_source(str(award), ctx)
    result: int = int(value2)
    return result


def legal_show_moves(state: Any, phase: dict[str, Any]) -> list[dict[str, Any]]:
    """One no-choice move per reveal step, then a finisher."""
    shown = int(state.mech.get("shown", 0))
    order = list(_params(state).get("order", []))
    if shown >= len(order):
        return [{"show": "done"}]
    return [{"show": shown}]


def apply_show_move(state: Any, move: dict[str, Any], rng: Any) -> Any:
    params = _params(state)
    order = list(params.get("order", []))
    shown = int(state.mech.get("shown", 0))
    if shown >= len(order):
        from .context import advance_rng
        from .engine import _after_cycle

        state = replace(state, mech={**state.mech, "show_done": True})
        state = replace(state, phase_index=len(state.ruleset["phases"]))
        state = advance_rng(state, rng)
        return _after_cycle(state, rng)
    step = order[shown]
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    zone_id = step.get("zone", "hand")
    if "seat" in step:
        seat = int(evaluate_source(str(step["seat"]), ctx))
        cards = list(state.zones.cards_of(zone_id, seat))
    else:
        seat = None
        cards = list(state.zones.cards_of(zone_id, None))
    starter = _starter_card(state, params)
    is_crib = bool(step.get("isCrib", False))
    points = _points_for(state, params, cards, starter, is_crib)
    awardee = _step_awardee(state, step, ctx)
    if points:
        state, ctx = build_ctx(state)
        _load_defs(state, ctx)
        from .expr import EvalContext

        base = ctx.lookup
        ctx_award = EvalContext(
            lookup=lambda n: awardee if n == "awardee" else base(n),
            functions=ctx.functions,
        )
        state = _assign(
            state, params.get("award", "match.score[awardee]"), points, ctx_award, add=True
        )
    state = replace(state, mech={**state.mech, "shown": shown + 1})
    state = replace(
        state,
        log=state.log + ({"event": "show", "seat": awardee, "zone": zone_id, "points": points},),
    )
    return state


def _starter_card(state: Any, params: dict[str, Any]) -> str | None:
    starter_zone = params.get("with")
    if not starter_zone:
        return None
    cards = state.zones.cards_of(str(starter_zone), None)
    return cards[0] if cards else None


def _points_for(
    state: Any, params: dict[str, Any], cards: list[str], starter: str | None, is_crib: bool
) -> int:
    from .countplay import hand_score

    return hand_score(cards, starter, is_crib)


handler("show")(legal_show_moves)
applier("show")(apply_show_move)
