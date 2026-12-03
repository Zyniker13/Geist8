"""auction.rounds: euchre-style bidding — seats in rotation make calls."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .context import build_ctx
from .effects import run_effects
from .engine import applier, handler
from .expr import EvalContext, evaluate_source
from .trick import _load_defs


def _rotation_start(state: Any, params: dict[str, Any]) -> int:
    expr = params.get("firstBidder", "left(dealer, 1)")
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    return int(evaluate_source(str(expr), ctx))


def _active(state: Any, seat: int) -> bool:
    result: bool = seat is not None and 0 <= seat < state.num_seats
    return result


def legal_auction_moves(state: Any, phase: dict[str, Any]) -> list[dict[str, Any]]:
    params = phase.get("params", {})
    rounds = params.get("rounds", [])
    round_i = state.mech.get("auction_round", 0)
    if round_i >= len(rounds):
        return []
    rnd = rounds[round_i]
    # 'before' moves run once when the round opens
    turn = state.mech.get("auction_turn")
    if turn is None:
        turn = _rotation_start(state, params)
    calls = rnd.get("calls", [])
    moves: list[dict[str, Any]] = []
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    inner = EvalContext(
        lookup=lambda n: turn if n == "seat" else ctx.lookup(n), functions=ctx.functions
    )
    for call in calls:
        allowed = call.get("allowed", "true")
        if str(allowed) != "true":
            try:
                ok = bool(evaluate_source(str(allowed), inner))
            except Exception:
                ok = True
            if not ok:
                continue
        if "param" in call:
            values = _call_values(state, call, inner)
            for v in values:
                moves.append({"seat": turn, "call": call["id"], "param": v})
        else:
            moves.append({"seat": turn, "call": call["id"]})
    return moves


def _call_values(state: Any, call: dict[str, Any], ctx: EvalContext) -> list[Any]:
    spec = call.get("paramValues", "strains")
    if spec == "strains":
        return ["H", "D", "C", "S"]
    return list(spec)


def apply_auction_call(state: Any, move: dict[str, Any], rng: Any) -> Any:
    params = _params(state)
    rounds = params.get("rounds", [])
    round_i = state.mech.get("auction_round", 0)
    rnd = rounds[round_i]
    calls = {c["id"]: c for c in rnd.get("calls", [])}
    call = calls[move["call"]]
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    seat = int(move["seat"])
    call_view = {"id": move["call"], "param": move.get("param")}
    inner = EvalContext(
        lookup=lambda n: call_view if n == "call" else (seat if n == "seat" else ctx.lookup(n)),
        functions=ctx.functions,
    )
    # run the call's sets
    for set_effect in call.get("sets", []):
        if "param" in set_effect and "paramTo" in set_effect:
            continue
        to_src = set_effect.get("to", "true")
        if to_src == "param":
            value: Any = move.get("param")
        else:
            value = evaluate_source(str(to_src), inner)
        state = _assign_effect(state, set_effect["set"], value, inner)
    if "param" in call and "paramTo" in call:
        target = call["paramTo"]
        state = _assign_effect(state, target, move.get("param"), inner)
    on_call = params.get("onCall", [])
    for effect in on_call:
        cond = effect.get("if", "true")
        try:
            ok = bool(evaluate_source(str(cond), inner))
        except Exception:
            ok = False
        if ok:
            for set_effect in effect.get("then", []):
                if "set" not in set_effect:
                    continue
                to_src = set_effect.get("to", "true")
                if to_src == "call.alone":
                    value = bool(call.get("alone", False))
                else:
                    value = evaluate_source(str(to_src), inner)
                state = _assign_effect(state, set_effect["set"], value, inner)
    state = replace(state, log=state.log + ({"event": "call", "seat": seat, "call": move["call"]},))
    # advance the rotation; when every seat has called once in this round,
    # either the auction ends (endWhen) or the next round opens.
    turn = (seat + 1) % state.num_seats
    called = int(state.mech.get("auction_calls", 0)) + 1
    state = replace(state, mech={**state.mech, "auction_turn": turn, "auction_calls": called})
    end_when = rnd.get("endWhen", params.get("endWhen"))
    if end_when:
        try:
            if bool(evaluate_source(str(end_when), inner)):
                return _close_auction(state, params)
        except Exception:
            pass
    if called >= state.num_seats:
        state = replace(state, mech={**state.mech, "auction_calls": 0})
        if round_i + 1 < len(rounds):
            state = replace(
                state,
                mech={
                    **state.mech,
                    "auction_round": round_i + 1,
                    "auction_turn": _rotation_start(state, params),
                },
            )
            before = rounds[round_i + 1].get("before", [])
            if before:
                state = run_effects(state, before, ctx)
            return state
        all_pass = params.get("allPass", {})
        action = all_pass.get("action", "end")
        state = replace(state, log=state.log + ({"event": "allPass", "action": action},))
        if action == "redeal":
            # park a marker; the engine redeals this deal cycle
            return replace(state, mech={**state.mech, "auction_redeal": True, "auction_done": True})
        return _close_auction(state, params)
    return state


def _close_auction(state: Any, params: dict[str, Any]) -> Any:
    # leave the auction phase; the engine advances to the next phase
    state = replace(state, mech={**state.mech, "auction_done": True})
    # After a numeric-bid auction, the highest bidder is the declarer
    # ("the highest bid wins the deal and its bidder becomes the declarer").
    # Only when the ruleset declares a deal.declarer var and no call set it.
    if "declarer" in state.var_scope and state.vars["deal"].get("declarer", {}).get(0) is None:
        bids = state.vars["seat"].get("bid", {})
        best_seat, best_bid = None, 0
        for entry in state.log:
            if entry.get("event") == "call" and entry.get("call", "").startswith("bid"):
                seat, amount = entry["seat"], int(entry["call"][3:])
                if amount >= best_bid:
                    best_seat, best_bid = seat, amount
        if best_seat is None and bids:
            ranked = sorted(bids.items(), key=lambda kv: (int(kv[1]), kv[0]), reverse=True)
            if ranked and ranked[0][1] > 0:
                best_seat = ranked[0][0]
        if best_seat is not None:
            deal_vars = dict(state.vars["deal"])
            deal_vars["declarer"] = {0: best_seat}
            vars_ = dict(state.vars)
            vars_["deal"] = deal_vars
            state = replace(state, vars=vars_)
    return state


def _params(state: Any) -> dict[str, Any]:
    from .engine import _current_phase

    result: dict[str, Any] = _current_phase(state).get("params", {})
    return result


def _assign_effect(state: Any, addr: str, value: Any, ctx: EvalContext) -> Any:
    from .effects import _assign

    result = _assign(state, addr, value, ctx, add=False)
    return result


def auction_done(state: Any) -> bool:
    return bool(state.mech.get("auction_done"))


handler("auction.rounds")(legal_auction_moves)
applier("auction.rounds")(apply_auction_call)
