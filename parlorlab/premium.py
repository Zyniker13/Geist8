"""auction.premium: the two-tier declare/reveal premium round (Ninety-Nine).

A player left of the dealer has the first option; each seat in turn may
pass, declare (turn the bid-cards face-up) or reveal (expose the whole
hand). A reveal overcalls a declare; the first offer of the top tier stands
(priority: with two reveals the earlier offer wins), so the round ends the
moment a reveal is made. After a declare the remaining seats each get one
response (pass or reveal); when the responses run out the declare stands.

State lives in mech["premium"] = {"turn", "holder", "tier", "responses",
"passes", "done"}; mech["premium_done"] is the phase's done-check. The
winning seat and tier are written to deal.declarer / deal.premium.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .context import build_ctx
from .engine import applier, handler
from .expr import EvalContext, evaluate_source
from .trick import _load_defs

TIER = {"declare": 0, "reveal": 1}


def _params(state: Any) -> dict[str, Any]:
    from .engine import _current_phase

    params: dict[str, Any] = _current_phase(state).get("params", {})
    return params


def _first_bidder(state: Any, params: dict[str, Any]) -> int:
    expr = params.get("firstBidder", "left(dealer, 1)")
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    return int(evaluate_source(str(expr), ctx))


def _premium_state(state: Any, params: dict[str, Any]) -> dict[str, Any]:
    st = dict(state.mech.get("premium", {}))
    if "turn" not in st:
        st["turn"] = _first_bidder(state, params)
    return st


def legal_premium_moves(state: Any, phase: dict[str, Any]) -> list[dict[str, Any]]:
    params = phase.get("params", {})
    st = _premium_state(state, params)
    if st.get("done"):
        return []
    calls = params.get("calls", ["pass", "declare", "reveal"])
    turn = int(st["turn"])
    out: list[dict[str, Any]] = []
    if "pass" in calls:
        out.append({"seat": turn, "call": "pass"})
    holder = st.get("holder")
    tier = st.get("tier")
    if holder is None:
        # No standing offer: any seat may open at declare or reveal.
        if "declare" in calls:
            out.append({"seat": turn, "call": "declare"})
        if "reveal" in calls:
            out.append({"seat": turn, "call": "reveal"})
    elif tier is not None and tier < max(TIER.values()):
        # A standing declare may be overcalled by a reveal.
        if "reveal" in calls and TIER["reveal"] > tier:
            out.append({"seat": turn, "call": "reveal"})
    return out


def _write_result(state: Any, seat: int, call: str | None) -> Any:
    """Write deal.declarer / deal.premium with the winning seat and tier."""
    from .effects import _assign

    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    inner = EvalContext(lookup=ctx.lookup, functions=ctx.functions)
    state = _assign(state, "deal.declarer", seat, inner, add=False)
    state = _assign(state, "deal.premium", call, inner, add=False)
    return state


def apply_premium_call(state: Any, move: dict[str, Any], rng: Any) -> Any:
    params = _params(state)
    st = _premium_state(state, params)
    seat = int(move["seat"])
    call = str(move["call"])
    n = state.num_seats
    log_entry: dict[str, Any] = {"event": "premiumCall", "seat": seat, "call": call}
    if call == "pass":
        if st.get("holder") is None:
            st["passes"] = int(st.get("passes", 0)) + 1
            if st["passes"] >= n:
                st["done"] = True
        else:
            st["responses"] = int(st.get("responses", 0)) - 1
            if st["responses"] <= 0:
                st["done"] = True
        st["turn"] = (seat + 1) % n
    else:
        st["holder"] = seat
        st["tier"] = TIER[call]
        st["turn"] = (seat + 1) % n
        if st["tier"] >= max(TIER.values()):
            # The top tier stands (priority: the earlier offer wins).
            st["done"] = True
        else:
            st["responses"] = n - 1
        state = _write_result(state, seat, call)
    state = replace(
        state,
        mech={
            **state.mech,
            "premium": st,
            "premium_done": bool(st.get("done")),
        },
        log=state.log + (log_entry,),
    )
    return state


def premium_done(state: Any) -> bool:
    return bool(state.mech.get("premium_done"))


handler("auction.premium")(legal_premium_moves)
applier("auction.premium")(apply_premium_call)
