"""exchange.pass: simultaneous left/right/across passing (hearts)."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .context import build_ctx
from .engine import MoveError, applier, handler
from .state import GameState, Seat


def _pass_offset(state: GameState, params: dict[str, Any]) -> int:
    """passOffset is a def in hearts (schedule-based); fall back to a via option."""
    defs = state.ruleset.get("defs", {})
    for key, body in defs.items():
        if key.split("(")[0].strip() == "passOffset":
            state, ctx = build_ctx(state)
            from .expr import evaluate, parse

            return int(evaluate(parse(body), ctx))
    via = params.get("via", "passOut")
    return int(state.options.get(via, 0))


def _targets(state: GameState, params: dict[str, Any], seat: Seat) -> Seat:
    target_expr = params.get("target", "left(seat, passOffset())")
    state, ctx = build_ctx(state)
    from .expr import EvalContext, evaluate_source

    base = ctx.lookup

    def lookup(name: str) -> Any:
        if name == "seat":
            return seat
        return base(name)

    inner = EvalContext(lookup=lookup, functions=ctx.functions)
    from .trick import _load_defs

    _load_defs(state, inner)
    return int(evaluate_source(str(target_expr), inner))


def legal_pass_moves(state: GameState, phase: dict[str, Any]) -> list[dict[str, Any]]:
    params = phase.get("params", {})
    offset = _pass_offset(state, params)
    if offset == 0:
        return []  # holder passes; no moves this deal
    count_expr = params.get("count", "3")
    state, ctx = build_ctx(state)
    from .expr import evaluate_source

    count = int(evaluate_source(str(count_expr), ctx))
    passed = set(state.mech.get("passed", []))
    moves: list[dict[str, Any]] = []
    for seat in range(state.num_seats):
        if seat in passed:
            continue  # this seat has already passed; don't offer a second pass
        hand = list(state.zones.cards_of("hand", seat))
        if len(hand) < count:
            raise MoveError(f"seat {seat} has too few cards to pass")
        # The pass is a player choice. For the reference interpreter, players
        # pick the lowest `count` cards sorted by rank-suit — seeded playtester
        # policies refine this later.
        chosen = sorted(hand)[:count]
        target = _targets(state, params, seat)
        moves.append({"seat": seat, "pass": chosen, "to": target})
    return moves


def apply_pass(state: GameState, move: dict[str, Any], rng: Any) -> GameState:
    params = _current_params(state)
    count_expr = params.get("count", "3")
    state, ctx = build_ctx(state)
    from .expr import evaluate_source

    count = int(evaluate_source(str(count_expr), ctx))
    seat = int(move["seat"])
    chosen = list(move.get("pass", []))
    if len(chosen) != count:
        raise MoveError(f"pass must include exactly {count} cards")
    hand = list(state.zones.cards_of("hand", seat))
    if not set(chosen) <= set(hand):
        raise MoveError("passed cards not in hand")
    target = _targets(state, params, seat)
    zones = state.zones
    for c in chosen:
        zones = zones.put("hand", seat, zones.get("hand", seat).remove_all((c,)))
    for c in chosen:
        zones = zones.put("hand", target, zones.get("hand", target).add(c, True))
    state = replace(state, zones=zones)
    passed = list(state.mech.get("passed", [])) + [seat]
    state = replace(state, mech={**state.mech, "passed": passed})
    state = replace(
        state, log=state.log + ({"event": "pass", "seat": seat, "to": target, "cards": chosen},)
    )
    return state


def _current_params(state: GameState) -> dict[str, Any]:
    from .engine import _current_phase

    params: dict[str, Any] = _current_phase(state).get("params", {})
    return params


def pass_complete(state: GameState) -> bool:
    """Every seat has passed exactly once (tracked in mech)."""
    return len(state.mech.get("passed", [])) >= state.num_seats


handler("exchange.pass")(legal_pass_moves)
applier("exchange.pass")(apply_pass)
