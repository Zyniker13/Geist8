"""exchange.proposal: a repeated, out-of-turn, conditional proposal exchange.

Écarté's "Je propose" loop (catalogue decision 0019): before play, the
proposer (the non-dealer has the first word) may propose; the responder
(the dealer) may buy — the proposer then lays down a chosen count of cards
and draws the same count from the talon — or reject, which ends the
exchange. The loop repeats until the proposer chooses to play or the
responder rejects, and play must begin at the latest when the talon is
exhausted (propose and buy are only offered while the talon holds a card,
so the proposer's only word then is `play`).

Params:
  proposer   expression naming the seat with the first word (default
             "left(dealer, 1)"); the responder is the next seat.
  talon      the zone the exchange draws from (default "talon").
  discardTo  the zone the laid-down cards go to (default "discard").
  maxBuy     the largest count a single exchange may move (default 5).
  declare    optional single-shot declaration offered to every seat whose
             `allowed` holds — Écarté's trump-king declaration:
             {"id": ..., "allowed": ..., "set": "deal.kingDeclared[seat]",
             "to": "true"}.

State lives in mech["proposal"] = {"turn": seat, "awaiting": bool},
mech["proposal_done"], and mech["proposal_exchanges"] (readable in the
DSL as exchanges()).

Moves:
  {"seat": s, "call": "propose" | "buy" | "reject" | "play"}
  {"seat": s, "call": "exchange", "discard": [card, ...]}
"""

from __future__ import annotations

from dataclasses import replace
from itertools import combinations
from typing import Any

from .auction import _assign_effect, _seat_lookup
from .context import build_ctx
from .engine import applier, handler
from .expr import EvalContext, evaluate_source
from .trick import _load_defs


def _params(state: Any) -> dict[str, Any]:
    from .engine import _current_phase

    params: dict[str, Any] = _current_phase(state).get("params", {})
    return params


def _seat_of(state: Any, expr: str) -> int:
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    return int(evaluate_source(str(expr), ctx))


def _roles(state: Any, params: dict[str, Any]) -> tuple[int, int]:
    proposer = _seat_of(state, params.get("proposer", "left(dealer, 1)"))
    return proposer, (proposer + 1) % state.num_seats


def _stock(state: Any, params: dict[str, Any]) -> int:
    return len(state.zones.get(str(params.get("talon", "talon")), None).cards)


def _declare_moves(state: Any, params: dict[str, Any]) -> list[dict[str, Any]]:
    """The optional single-shot declaration call (Écarté's trump king)."""
    decl = params.get("declare")
    if not isinstance(decl, dict):
        return []
    spent = state.mech.get("declare_spent") or {}
    if decl["id"] in spent:
        return []
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    out: list[dict[str, Any]] = []
    for seat in range(state.num_seats):
        inner = EvalContext(lookup=_seat_lookup(ctx, seat), functions=ctx.functions)
        allowed = str(decl.get("allowed", "true"))
        if allowed != "true":
            try:
                ok = bool(evaluate_source(allowed, inner))
            except Exception:
                ok = True
            if not ok:
                continue
        out.append({"seat": seat, "call": decl["id"]})
    return out


def legal_proposal_moves(state: Any, phase: dict[str, Any]) -> list[dict[str, Any]]:
    params = phase.get("params", {})
    proposer, responder = _roles(state, params)
    stock = _stock(state, params)
    moves = _declare_moves(state, params)
    prop = state.mech.get("proposal") or {}
    if prop.get("awaiting"):
        # The responder bought: the proposer lays down the discard.
        hand = list(state.zones.cards_of("hand", proposer))
        max_k = min(int(params.get("maxBuy", 5)), stock, len(hand))
        for k in range(1, max_k + 1):
            for combo in combinations(hand, k):
                moves.append({"seat": proposer, "call": "exchange", "discard": list(combo)})
        return moves
    if prop.get("turn") == responder:
        # The proposer proposed: the responder buys or rejects.
        if stock >= 1:
            moves.append({"seat": responder, "call": "buy"})
        moves.append({"seat": responder, "call": "reject"})
        return moves
    # The proposer's word: propose (while the talon holds a card) or play.
    if stock >= 1:
        moves.append({"seat": proposer, "call": "propose"})
    moves.append({"seat": proposer, "call": "play"})
    return moves


def apply_proposal_move(state: Any, move: dict[str, Any], rng: Any) -> Any:
    params = _params(state)
    seat = int(move["seat"])
    call = str(move["call"])
    decl = params.get("declare")
    if isinstance(decl, dict) and call == decl.get("id"):
        # The declaration: run its sets with `seat` bound, single-shot.
        state2, ctx = build_ctx(state)
        _load_defs(state2, ctx)
        inner = EvalContext(lookup=_seat_lookup(ctx, seat), functions=ctx.functions)
        value = evaluate_source(str(decl.get("to", "true")), inner)
        state = _assign_effect(state, decl["set"], value, inner)
        spent = dict(state.mech.get("declare_spent") or {})
        spent[call] = True
        state = replace(state, mech={**state.mech, "declare_spent": spent})
        state = replace(
            state,
            log=state.log + ({"event": "declare", "seat": seat, "call": call},),
        )
        return state
    proposer, responder = _roles(state, params)
    if call == "propose":
        state = replace(
            state,
            mech={
                **state.mech,
                "proposal": {"turn": responder},
                "proposal_made": int(state.mech.get("proposal_made", 0)) + 1,
            },
            log=state.log + ({"event": "propose", "seat": seat},),
        )
        return state
    if call == "buy":
        state = replace(
            state,
            mech={**state.mech, "proposal": {"turn": proposer, "awaiting": True}},
            log=state.log + ({"event": "buy", "seat": seat},),
        )
        return state
    if call in ("reject", "play"):
        mech = {**state.mech, "proposal_done": True}
        if call == "reject":
            mech["proposal_rejected"] = int(state.mech.get("proposal_rejected", 0)) + 1
        state = replace(
            state,
            mech=mech,
            log=state.log + ({"event": call, "seat": seat},),
        )
        return state
    if call == "exchange":
        cards = tuple(str(c) for c in move["discard"])
        discard_to = str(params.get("discardTo", "discard"))
        talon_id = str(params.get("talon", "talon"))
        zones = state.zones
        hand = zones.get("hand", seat).remove_all(cards)
        zones = zones.put("hand", seat, hand)
        dest = zones.get(discard_to, None)
        zones = zones.put(discard_to, None, dest.extend(cards, False))
        source, drawn = zones.get(talon_id, None).take_top(len(cards))
        zones = zones.put(talon_id, None, source)
        zones = zones.put("hand", seat, zones.get("hand", seat).extend(drawn, True))
        state = replace(
            state,
            zones=zones,
            mech={
                **state.mech,
                "proposal": {"turn": proposer},
                "proposal_exchanges": int(state.mech.get("proposal_exchanges", 0)) + 1,
            },
            log=state.log + ({"event": "exchange", "seat": seat, "count": len(cards)},),
        )
        return state
    raise ValueError(f"unknown proposal call {call!r}")


def proposal_done(state: Any) -> bool:
    return bool(state.mech.get("proposal_done"))


handler("exchange.proposal")(legal_proposal_moves)
applier("exchange.proposal")(apply_proposal_move)
