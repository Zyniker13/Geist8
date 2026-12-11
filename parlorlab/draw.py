"""draw.turn (golf): draw from stock or take the top discard, then swap
the drawn card for a layout card, or knock to end the deal.

GLF-1.1: six cards face down per layout; stock face down, one card
         revealed to the discard.
GLF-3.1: clockwise from the dealer's left. On your turn draw from the
         stock or take the top discard, or knock to end the deal. If you
         draw you may replace one layout card (discarding it) — a stock
         card may also be discarded unused; a taken discard must be used.
GLF-4.1: layout scoring by card value (see score phase).
GLF-5.1: match of `options.deals` deals; lowest total wins.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .engine import applier, handler
from .state import Card, GameState

_MECH = "draw.turn"


def _top(zone_cards: tuple[Card, ...]) -> Any:
    return zone_cards[-1] if zone_cards else None


def draw_enter(state: GameState) -> GameState:
    """draw.turn starts with leftOfDealer — the deal ends on seat 0's lap,
    so the first player is seat 1 in a 4-seat game (clockwise)."""
    first = 1 % max(int(state.num_seats), 1)
    return replace(state, mech={**state.mech, "draw_turn": first})


def draw_done(state: GameState) -> bool:
    """The draw phase ends when a knock has been recorded AND (if the phase
    asks for a final round) every other seat has taken that last turn.

    Thirty-One (decision 0055) knocks and then gives each other player one
    final draw-and-discard turn before the hand is revealed and scored; golf
    (no `finalRound`) ends the deal immediately on the knock, as before.
    """
    if not state.mech.get("draw_knocked"):
        return False
    if not state.mech.get("draw_final_round"):
        return True
    return bool(state.mech.get("draw_final_done"))


def draw_moves(state: GameState) -> list[dict[str, Any]]:
    turn = int(state.mech.get("draw_turn", 0))
    stock = state.zones.get("stock", None)
    discard = state.zones.get("discard", None)
    hand = state.zones.cards_of("layout", turn)
    moves: list[dict[str, Any]] = []
    # After a knock with a final round, each remaining seat takes exactly one
    # more draw/discard turn and may not knock again.
    in_final = bool(state.mech.get("draw_in_final"))
    # Thirty-One (0027): the immediate declare-31. A seat whose hand value
    # reaches `declare.at` may declare instead of drawing; the declaration
    # ends the deal (every other seat loses a life, scored in the score
    # phase). A declared 31 is the only way to claim it — a seat that does
    # not declare when it can loses the claim (the hand counts as 30), so the
    # declare move is offered exactly when `declare.at` is reached and the
    # seat has not already declared.
    declare = _params(state).get("declare")
    if isinstance(declare, dict) and not state.mech.get("draw_declared"):
        value = _hand_value(state, turn, declare)
        if value >= int(declare.get("at", 31)):
            moves.append({"seat": turn, "call": "declare"})
    if stock.cards:
        for card in hand:
            moves.append({"seat": turn, "drawFrom": "stock", "swap": str(card)})
        moves.append({"seat": turn, "drawFrom": "stock", "discard": True})
    if discard.cards:
        for card in hand:
            moves.append({"seat": turn, "drawFrom": "discard", "swap": str(card)})
    if not in_final:
        moves.append({"seat": turn, "call": "knock"})  # GLF-3.1 knock ends the deal
    return moves


def _hand_value(state: GameState, seat: int, declare: dict[str, Any]) -> int:
    """The seat's hand value under the ruleset's `declare.value` def.

    The def is a ruleset expression over `layout(seat)` (the draw mechanic's
    seat zone; Thirty-One's best single suit: ace 11, court 10, else pip;
    three of a suit sum, two sum or the odd card if higher, three suits the
    highest single card). With no def the value is the plain sum of the
    hand's card values.
    """
    from .context import build_ctx
    from .expr import EvalContext, evaluate_source
    from .trick import _load_defs

    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    inner = EvalContext(
        lookup=lambda n: seat if n == "seat" else ctx.lookup(n), functions=ctx.functions
    )
    expr = str(declare.get("value", "layout(seat).sum(c, cardValue(c))"))
    try:
        return int(evaluate_source(expr, inner))
    except Exception:
        return 0


def legal_draw_moves(state: GameState, _phase: dict[str, Any]) -> list[dict[str, Any]]:
    return draw_moves(state)


handler(_MECH)(legal_draw_moves)


def draw_apply(state: GameState, move: dict[str, Any]) -> GameState:
    seat = int(move["seat"])
    if move.get("call") == "knock":
        params = _params(state)
        mech = dict(state.mech)
        mech["draw_knocked"] = True
        mech["draw_knocked_seat"] = seat
        if params.get("knock", {}).get("finalRound"):
            # Thirty-One (decision 0055): the knock gives every other seat one
            # final draw-and-discard turn before the hand is scored. The turn
            # advances past the knocker, so the final round is exactly the
            # num_seats - 1 other seats.
            mech["draw_final_round"] = True
            mech["draw_in_final"] = True
            mech["draw_final_remaining"] = int(state.num_seats) - 1
            mech["draw_turn"] = (seat + 1) % int(state.num_seats)
        state = replace(state, mech=mech)
        return replace(state, log=(*state.log, {"event": "knock", "seat": seat}))
    source = move["drawFrom"]
    src_zone, taken = state.zones.get(source, None).take_top()
    zones = state.zones.put(source, None, src_zone)
    discards: list[Card] = []
    swap = move.get("swap")
    if swap is not None:
        out = str(swap)
        layout_zone = state.zones.get("layout", seat)
        zones = zones.put("layout", seat, layout_zone.remove_all((out,)).add(taken[0]))
        discards.append(out)
    else:
        # No swap: the drawn card itself is discarded (GLF-3.1 draw-discard).
        discards.append(taken[0])
    disc = zones.get("discard", None)
    zones = zones.put("discard", None, disc.extend(tuple(discards)))
    log = (*state.log, {"event": "draw", "seat": seat, "from": source})
    return replace(state, zones=zones, log=log)


def _params(state: GameState) -> dict[str, Any]:
    from .engine import _current_phase

    params: dict[str, Any] = _current_phase(state).get("params", {})
    return params


def _write_deal_var(state: GameState, name: str, value: Any) -> GameState:
    """Write a deal-scope var when the ruleset declares it (Thirty-One's
    score phase reads deal.declared / deal.declaredSeat / deal.knocked /
    deal.knockedSeat; the mech flags are not DSL-readable)."""
    if name not in state.var_scope or state.var_scope.get(name) != "deal":
        return state
    from .context import build_ctx
    from .effects import _assign
    from .expr import EvalContext
    from .trick import _load_defs

    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    inner = EvalContext(lookup=ctx.lookup, functions=ctx.functions)
    return _assign(state, f"deal.{name}", value, inner, add=False)


def apply_draw_move(state: GameState, move: dict[str, Any], _phase: dict[str, Any]) -> GameState:
    knocked = move.get("call") == "knock"
    declared = move.get("call") == "declare"
    if declared:
        # Thirty-One (0027): the immediate declare-31 ends the deal; the score
        # phase pays every other seat a life (the declaring seat is recorded
        # in mech so the score effect can tell who declared).
        mech = dict(state.mech)
        mech["draw_declared"] = True
        mech["draw_declared_seat"] = int(move["seat"])
        mech["draw_knocked"] = True  # the deal ends like a knock
        mech["draw_final_round"] = False  # no final round after a declare
        state = replace(state, mech=mech)
        state = _write_deal_var(state, "declared", True)
        state = _write_deal_var(state, "declaredSeat", int(move["seat"]))
        return replace(state, log=(*state.log, {"event": "declare", "seat": int(move["seat"])}))
    state = draw_apply(state, move)
    mech = dict(state.mech)
    if knocked:
        # The knock already advanced the turn past the knocker and opened the
        # final round; do not count the knock itself as a final-round turn.
        state = _write_deal_var(state, "knocked", True)
        state = _write_deal_var(state, "knockedSeat", int(move["seat"]))
        return replace(state, mech=mech)
    if mech.get("draw_in_final"):
        # Count down the final round; when every other seat has taken its one
        # last turn, the phase is done (draw_done reads draw_final_done).
        remaining = int(mech.get("draw_final_remaining", 0)) - 1
        mech["draw_final_remaining"] = remaining
        if remaining <= 0:
            mech["draw_in_final"] = False
            mech["draw_final_done"] = True
    turn = (int(move["seat"]) + 1) % int(state.num_seats)
    mech["draw_turn"] = turn
    return replace(state, mech=mech)


applier(_MECH)(apply_draw_move)
