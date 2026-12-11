"""auction.ladder: a bidding ladder of levels × strains (bridge-style)."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .context import build_ctx
from .engine import applier, handler
from .expr import EvalContext, evaluate_source
from .trick import _load_defs


def _params(state: Any) -> dict[str, Any]:
    from .engine import _current_phase

    result: dict[str, Any] = _current_phase(state).get("params", {})
    return result


def _strains(state: Any, params: dict[str, Any]) -> list[str]:
    strains = params.get("ladder", {}).get("strains", "strains")
    if isinstance(strains, list):
        return [str(s) for s in strains]
    # A bare name refers to doc.orders[strains] (bridge's "strains" order).
    orders = state.ruleset.get("orders", {})
    if isinstance(strains, str) and strains in orders:
        return [str(s) for s in orders[strains]]
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    value = evaluate_source(str(strains), ctx)
    if isinstance(value, (list, tuple)):
        return [str(s) for s in value]
    return ["C", "D", "H", "S", "NT"]


def _ladder_ranks(state: Any, params: dict[str, Any]) -> list[tuple[int, str]]:
    ladder = params.get("ladder", {})
    levels = ladder.get("levels", [1, 7])
    if levels and isinstance(levels[0], str):
        # Discrete named contracts (skat-style: C, D, H, S, grand, null) —
        # each listed level is one rung, ordered as given.
        return [(i, str(name)) for i, name in enumerate(levels)]
    strains = _strains(state, params)
    lo, hi = int(levels[0]), int(levels[-1])
    return [(lvl, s) for lvl in range(lo, hi + 1) for s in strains]


def _call_history(state: Any) -> list[dict[str, Any]]:
    result = list(state.mech.get("ladder_calls", []))
    return result


def _last_bid(state: Any) -> dict[str, Any] | None:
    for entry in reversed(_call_history(state)):
        if entry["call"] == "bid":
            bid: dict[str, Any] = entry
            return bid
    return None


def _doubled(state: Any) -> str | None:
    bid = _last_bid(state)
    return bid.get("doubling") if bid else None


def _turn(state: Any, params: dict[str, Any]) -> int:
    turn = state.mech.get("ladder_turn")
    if turn is not None:
        return int(turn)
    first = params.get("firstBidder", "dealer")
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    return int(evaluate_source(str(first), ctx))


def legal_ladder_moves(state: Any, phase: dict[str, Any]) -> list[dict[str, Any]]:
    params = _params(state)
    turn = _turn(state, params)
    moves: list[dict[str, Any]] = [{"seat": turn, "call": "pass"}]
    last = _last_bid(state)
    ranks = _ladder_ranks(state, params)
    # legal bids: any contract above the current one
    if last is None:
        bid_index = -1
    else:
        bid_index = ranks.index((int(last["level"]), last["strain"]))
    for lvl, strain in ranks[bid_index + 1 :]:
        moves.append({"seat": turn, "call": "bid", "level": lvl, "strain": strain})
    # double only against the opponents' bid; redouble restores
    doubled = _doubled(state)
    if last is not None and doubled is None:
        if int(last["seat"]) % 2 != turn % 2:
            moves.append({"seat": turn, "call": "double"})
    elif doubled == "double" and last is not None and int(last["seat"]) % 2 == turn % 2:
        moves.append({"seat": turn, "call": "redouble"})
    return moves


def apply_ladder_move(state: Any, move: dict[str, Any], rng: Any) -> Any:
    params = _params(state)
    seat = int(move["seat"])
    call = move["call"]
    history = _call_history(state)
    if call == "bid":
        history.append(
            {
                "seat": seat,
                "call": "bid",
                "level": int(move["level"]),
                "strain": str(move["strain"]),
            }
        )
    elif call in ("double", "redouble"):
        bid = _last_bid(state)
        if bid is not None:
            bid = dict(bid)
            bid["doubling"] = call
            history[-1] = bid
        history.append({"seat": seat, "call": call})
    else:
        history.append({"seat": seat, "call": "pass"})
    state = replace(
        state,
        mech={**state.mech, "ladder_calls": history, "ladder_turn": (seat + 1) % state.num_seats},
    )
    state = replace(
        state, log=state.log + ({"event": "call", "seat": seat, "call": _describe(move)},)
    )
    return _check_auction_end(state, params, history)


def _describe(move: dict[str, Any]) -> str:
    if move["call"] == "bid":
        return f"{move['level']}{move['strain']}"
    return str(move["call"])


def _consecutive_passes(history: list[dict[str, Any]]) -> int:
    n = 0
    for entry in reversed(history):
        if entry["call"] == "pass":
            n += 1
        else:
            break
    return n


def _check_auction_end(state: Any, params: dict[str, Any], history: list[dict[str, Any]]) -> Any:
    last = _last_bid(state)
    end = params.get("end", {})
    needed = int(end.get("consecutivePassesAfterBid", 1))
    if last is not None and _consecutive_passes(history) >= needed:
        return _set_result(state, params, last, history)
    if last is None and len(history) >= state.num_seats:
        return _all_pass(state, params)
    return state


def _set_result(
    state: Any, params: dict[str, Any], last: dict[str, Any], history: list[dict[str, Any]]
) -> Any:
    result = params.get("result", {})
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    contract = f"{last['level']}{last['strain']}"
    state = _store(state, result.get("contract", "deal.contract"), contract, ctx)
    declarer = _declarer_of(state, last, history)
    state = _store(state, result.get("declarer", {}).get("set", "deal.declarer"), declarer, ctx)
    # The winning level and strain are also storable on their own addresses
    # (Pedro's bid is a point total whose level names the contract size and
    # whose strain names trumps; a ruleset that needs one part alone — not
    # the concatenated contract string — stores it here instead of parsing).
    for key, addr in (("level", result.get("level")), ("strain", result.get("strain"))):
        if addr is None:
            continue
        addr = addr.get("set") if isinstance(addr, dict) else addr
        state = _store(state, str(addr), last[key], ctx)
    state = replace(state, mech={**state.mech, "ladder_done": True})
    state = replace(
        state,
        log=state.log + ({"event": "contract", "contract": contract, "declarer": declarer},),
    )
    return state


def _store(state: Any, addr: str, value: Any, ctx: EvalContext) -> Any:
    from .effects import _assign

    return _assign(state, addr, value, ctx, add=False)


def _declarer_of(state: Any, last: dict[str, Any], history: list[dict[str, Any]]) -> int:
    """First player of the winning side who named the final strain."""
    for entry in history:
        if (
            entry["call"] == "bid"
            and entry["strain"] == last["strain"]
            and int(entry["seat"]) % 2 == int(last["seat"]) % 2
        ):
            return int(entry["seat"])
    return int(last["seat"])


def _all_pass(state: Any, params: dict[str, Any]) -> Any:
    spec = params.get("allPass", {})
    action = spec.get("action", "end")
    if str(action).startswith("options."):
        state, ctx = build_ctx(state)
        _load_defs(state, ctx)
        value = state.options.get(str(action)[len("options.") :], "redealSameDealer")
        action = str(value)
    state = replace(state, log=state.log + ({"event": "allPass", "action": action},))
    if action in ("redealSameDealer", "redealNextDealer"):
        state = replace(state, mech={**state.mech, "ladder_redeal": True, "ladder_done": True})
    elif action == "void":
        # "void": the deal is thrown in; continue as if no contract was
        # made — the deal cycles without a declarer and scores nothing.
        state = replace(state, mech={**state.mech, "ladder_done": True, "ladder_void": True})
    else:
        state = replace(state, mech={**state.mech, "ladder_done": True})
    return state


def ladder_done(state: Any) -> bool:
    return bool(state.mech.get("ladder_done"))


def ladder_redeal(state: Any) -> bool:
    return bool(state.mech.get("ladder_redeal"))


handler("auction.ladder")(legal_ladder_moves)
applier("auction.ladder")(apply_ladder_move)
