"""auction.rounds: euchre-style bidding — seats in rotation make calls."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .context import build_ctx
from .effects import run_effects
from .engine import applier, handler
from .expr import EvalContext, evaluate_source
from .trick import _load_defs


def _rotation_start(state: Any, params: dict[str, Any], rnd: dict[str, Any] | None = None) -> int:
    # Proposal 0004: a round may name its own opening seat ("rotateTo"), e.g.
    # the declarer speaking alone after the bid. Falls back to firstBidder.
    expr = (rnd or {}).get("rotateTo") or params.get("firstBidder", "left(dealer, 1)")
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    return int(evaluate_source(str(expr), ctx))


def _skip_when(state: Any, rnd: dict[str, Any], turn: int) -> bool:
    """Proposal 0004: skipWhen seats the turn away from (one call per skipped
    seat, logged) so a declarer-only round does not dead-end."""
    expr = rnd.get("skipWhen")
    if not expr:
        return False
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    inner = EvalContext(
        lookup=lambda n: turn if n == "seat" else ctx.lookup(n), functions=ctx.functions
    )
    try:
        return bool(evaluate_source(str(expr), inner))
    except Exception:
        return False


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
        turn = _rotation_start(state, params, rnd)
    # Proposal 0004: a declarer-only round excuses seats the round's skipWhen
    # names; the excuse surfaces as an implicit skip move (pure legalMoves —
    # the applier logs it and advances), so the phase cannot dead-end.
    if _skip_when(state, rnd, turn):
        return [{"seat": turn, "call": "skip"}]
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
        if call.get("kind") == "numericBid":
            # Decision 0045: a bidder-chosen integer trick-count plus a suit.
            # The count must strictly exceed the highest count bid so far.
            for pair in _numeric_bid_values(call, _current_bid_count(state)):
                moves.append({"seat": turn, "call": call["id"], "param": pair})
            continue
        if "param" in call:
            values = _call_values(state, call, inner)
            for v in values:
                moves.append({"seat": turn, "call": call["id"], "param": v})
        else:
            moves.append({"seat": turn, "call": call["id"]})
    # Proposal 0006: anyTime calls are offered to every seat whose `allowed`
    # admits it, regardless of the rotation — the coinche can be sprung at
    # any moment while the auction is open.
    moves.extend(_anytime_moves(state, params, ctx))
    return moves


def _anytime_moves(state: Any, params: dict[str, Any], ctx: EvalContext) -> list[dict[str, Any]]:
    """Legal out-of-turn calls (proposal 0006's `anyTime` block)."""
    spec = params.get("anyTime")
    if not isinstance(spec, dict):
        return []
    spent = state.mech.get("anytime_spent") or {}
    if not isinstance(spent, dict):
        spent = {}
    out: list[dict[str, Any]] = []
    for seat in range(state.num_seats):
        inner = EvalContext(lookup=_seat_lookup(ctx, seat), functions=ctx.functions)
        for call in spec.get("calls", []):
            if call.get("id") in spent:
                continue
            allowed = call.get("allowed", "true")
            if str(allowed) != "true":
                try:
                    ok = bool(evaluate_source(str(allowed), inner))
                except Exception:
                    ok = True
                if not ok:
                    continue
            if "param" in call:
                for v in _call_values(state, call, inner):
                    out.append({"seat": seat, "call": call["id"], "param": v})
            else:
                out.append({"seat": seat, "call": call["id"]})
    return out


def _seat_lookup(ctx: EvalContext, seat: int) -> Any:
    """An eval lookup with `seat` bound to the acting seat (proposal 0006)."""

    def lookup(name: str) -> Any:
        return seat if name == "seat" else ctx.lookup(name)

    return lookup


def _apply_anytime_call(state: Any, any_spec: dict[str, Any], move: dict[str, Any]) -> Any:
    """Run an out-of-turn call (proposal 0006): sets with `seat` bound, no
    rotation advance, then `closes` (end the auction) or `after` (jump to
    the named round)."""
    calls = {c["id"]: c for c in any_spec.get("calls", [])}
    call = calls[move["call"]]
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    seat = int(move["seat"])
    call_view = {"id": move["call"], "param": move.get("param")}
    inner = EvalContext(
        lookup=lambda n: call_view if n == "call" else (seat if n == "seat" else ctx.lookup(n)),
        functions=ctx.functions,
    )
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
    # Re-read the context after the sets: `closes`/`after` must see values
    # the call itself wrote (the same staleness class the M6 score-phase
    # fix addressed).
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    inner = EvalContext(
        lookup=lambda n: call_view if n == "call" else (seat if n == "seat" else ctx.lookup(n)),
        functions=ctx.functions,
    )
    state = replace(
        state,
        log=state.log + ({"event": "call", "seat": seat, "call": move["call"]},),
        mech={
            **state.mech,
            "anytime_spent": {**(state.mech.get("anytime_spent") or {}), move["call"]: True},
        },
    )
    after = call.get("after") or any_spec.get("after")
    if after:
        rounds = state.ruleset["phases"][_params_phase_index(state)]["params"].get("rounds", [])
        for j, r in enumerate(rounds):
            if r.get("id") == after:
                return replace(
                    state,
                    mech={
                        **state.mech,
                        "auction_round": j,
                        "auction_turn": _rotation_start(state, any_spec, r),
                        "auction_calls": 0,
                    },
                )
    closes = any_spec.get("closes")
    if closes:
        try:
            if bool(evaluate_source(str(closes), inner)):
                return _close_auction(state, _params(state))
        except Exception:
            pass
    return state


def _params_phase_index(state: Any) -> int:
    return int(state.phase_index)


def _call_values(state: Any, call: dict[str, Any], ctx: EvalContext) -> list[Any]:
    spec = call.get("paramValues", "strains")
    if spec == "strains":
        return ["H", "D", "C", "S"]
    return list(spec)


def _numeric_bid_values(call: dict[str, Any], current_count: int) -> list[dict[str, Any]]:
    """The (count, suit) pairs a numericBid call may offer (decision 0045).

    A numericBid bid is a bidder-chosen integer trick-count plus a trump suit
    (or NT). The count must STRICTLY exceed the highest count bid so far
    (current_count); the suit may be anything in `suits`. So the offered moves
    are every (count, suit) with count in (current_count, max].
    """
    lo = int(call.get("min", 1))
    hi = int(call.get("max", 9))
    suits = call.get("suits", ["H", "D", "C", "S", "NT"])
    out: list[dict[str, Any]] = []
    for count in range(max(lo, current_count + 1), hi + 1):
        for suit in suits:
            out.append({"count": count, "suit": suit})
    return out


def _current_bid_count(state: Any) -> int:
    """The highest trick-count bid so far this deal (0 before any bid).

    The bid var's storage scope comes from its declaration (a `seatDeal` bid
    lives in the seat scope, a `deal` bid in the deal scope), so read the
    declared scope rather than assuming the `deal.` display prefix.
    """
    scope = state.var_scope.get("bid", "deal")
    bid_table = state.vars.get(scope, {}).get("bid", {})
    counts = [int(v) for v in bid_table.values() if v is not None]
    return max(counts) if counts else 0


def apply_auction_call(state: Any, move: dict[str, Any], rng: Any) -> Any:
    # Proposal 0004: the implicit skip move just advances the rotation.
    if move.get("call") == "skip":
        seat = int(move["seat"])
        state = replace(
            state,
            log=state.log + ({"event": "skip", "seat": seat},),
            mech={
                **state.mech,
                "auction_turn": (seat + 1) % state.num_seats,
                "auction_calls": int(state.mech.get("auction_calls", 0)) + 1,
            },
        )
        # A full circuit of skips closes the round like any other.
        if int(state.mech.get("auction_calls", 0)) >= state.num_seats:
            params = _params(state)
            rounds = params.get("rounds", [])
            round_i = int(state.mech.get("auction_round", 0))
            state = replace(state, mech={**state.mech, "auction_calls": 0})
            if round_i + 1 < len(rounds):
                state = replace(
                    state,
                    mech={
                        **state.mech,
                        "auction_round": round_i + 1,
                        "auction_turn": _rotation_start(state, params, rounds[round_i + 1]),
                    },
                )
            else:
                state = _close_auction(state, params)
        return state
    params = _params(state)
    rounds = params.get("rounds", [])
    round_i = state.mech.get("auction_round", 0)
    any_spec = params.get("anyTime")
    if isinstance(any_spec, dict) and any(
        c["id"] == move["call"] for c in any_spec.get("calls", [])
    ):
        return _apply_anytime_call(state, any_spec, move)
    rnd = rounds[round_i]
    calls = {c["id"]: c for c in rnd.get("calls", [])}
    call = calls[move["call"]]
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    seat = int(move["seat"])
    param = move.get("param")
    # Decision 0045: a numericBid param is a {count, suit} pair; expose its
    # fields as call.count / call.suit so a ruleset's sets can target them.
    call_view: dict[str, Any] = {"id": move["call"], "param": param}
    if isinstance(param, dict):
        call_view["count"] = param.get("count")
        call_view["suit"] = param.get("suit")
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
            value: Any = param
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
    # Decision 0048 (Schieber Jass push): a call may carry `nextTurn`, an
    # expression evaluated with the acting seat bound, to route the turn to a
    # named seat instead of the adjacent one — the push is a two-seat
    # negotiation (forehand proposes, then forehand's partner finalizes), so
    # the partner's call sets nextTurn to close the round.
    next_turn_expr = call.get("nextTurn")
    if next_turn_expr:
        state2, ctx2 = build_ctx(state)
        _load_defs(state2, ctx2)
        inner2 = EvalContext(
            lookup=lambda n: seat if n == "seat" else ctx2.lookup(n),
            functions=ctx2.functions,
        )
        try:
            turn = int(evaluate_source(str(next_turn_expr), inner2))
        except Exception:
            turn = (seat + 1) % state.num_seats
    else:
        turn = (seat + 1) % state.num_seats
    called = int(state.mech.get("auction_calls", 0)) + 1
    state = replace(state, mech={**state.mech, "auction_turn": turn, "auction_calls": called})
    end_when = rnd.get("endWhen", params.get("endWhen"))
    if end_when:
        # Rebuild the context AFTER the call's sets so endWhen sees the values
        # the call wrote (the same staleness class the M6 score-phase fix and
        # the anytime `closes`/`after` re-read addressed): a two-seat push's
        # finalize sets deal.finalized, and endWhen must see it to close.
        state, ctx = build_ctx(state)
        _load_defs(state, ctx)
        inner = EvalContext(
            lookup=lambda n: call_view if n == "call" else (seat if n == "seat" else ctx.lookup(n)),
            functions=ctx.functions,
        )
        try:
            if bool(evaluate_source(str(end_when), inner)):
                return _close_auction(state, params)
        except Exception:
            pass
    if called >= state.num_seats:
        state = replace(state, mech={**state.mech, "auction_calls": 0})
        # Proposal 0004: a round may redeal on its own all-pass (Schafkopf
        # throws the hand in when nobody announces). Only when every call in
        # the round was one of allPass.calls (default ["pass"]) — an announce
        # among them means the round spoke, and play follows instead.
        round_pass = rnd.get("allPass")
        if round_pass is not None:
            passive = set(round_pass.get("calls", ["pass"]))
            # count only calls made in this round: take the last `called`
            # call entries from the log (the counter was just reset above).
            recent = [e for e in state.log if e.get("event") == "call"]
            recent = recent[-called:]
            if recent and all(e.get("call") in passive for e in recent):
                if round_pass.get("action") == "redeal":
                    state = replace(
                        state,
                        log=state.log
                        + ({"event": "allPass", "action": "redeal", "round": round_i},),
                        mech={**state.mech, "auction_redeal": True, "auction_done": True},
                    )
                    return state
                if round_pass.get("action") == "end":
                    state = _close_auction(state, params)
                    return state
        if round_i + 1 < len(rounds):
            state = replace(
                state,
                mech={
                    **state.mech,
                    "auction_round": round_i + 1,
                    "auction_turn": _rotation_start(state, params, rounds[round_i + 1]),
                },
            )
            before = rounds[round_i + 1].get("before", [])
            if before:
                state = run_effects(state, before, ctx)
            return state
        all_pass = params.get("allPass", {})
        action = all_pass.get("action", "end")
        # Proposal 0004: the params-level allPass also honours allPass.calls
        # (default ["pass"]) so a round where someone bid does not redeal.
        passive = set(all_pass.get("calls", ["pass"]))
        recent = [e for e in state.log if e.get("event") == "call"]
        recent = recent[-called:]
        if recent and not all(e.get("call") in passive for e in recent):
            # Someone spoke: the highest bidder closes the auction normally.
            return _close_auction(state, params)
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
            call_name = entry.get("call", "")
            if entry.get("event") == "call" and call_name.startswith("bid"):
                # The call name is "bid<N>" for a ladder bid; a numericBid
                # call may be named plainly "bid" (Preferans), whose amount
                # is not in the name — skip those (the bid var carries it).
                digits = call_name[3:]
                if not digits.isdigit():
                    continue
                seat, amount = entry["seat"], int(digits)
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
