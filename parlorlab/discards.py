"""exchange.discardTo: every seat discards a fixed count from hand to a zone."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .engine import _current_phase, applier, handler


def _count(state: Any, params: dict[str, Any]) -> int:
    value = params.get("count", 1)
    state2, ctx = build_ctx_pair(state)
    from .expr import evaluate_source

    return int(evaluate_source(str(value), ctx))


def build_ctx_pair(state: Any) -> tuple[Any, Any]:
    from .context import build_ctx
    from .trick import _load_defs

    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    return state, ctx


def _active_seats(state: Any, params: dict[str, Any]) -> list[int]:
    """The seats that discard, honoring an optional `seats` filter.

    Dreiertarock's declarer discards three from hand after picking up the
    talon, alone; the default (no `seats`) is every seat, the pre-existing
    behaviour. `seats` is a ruleset expression evaluated per deal (e.g.
    "[deal.declarer]" so only the declarer discards).
    """
    seats_expr = params.get("seats")
    if not seats_expr:
        return list(range(state.num_seats))
    from .expr import evaluate_source

    state2, ctx = build_ctx_pair(state)
    value = evaluate_source(str(seats_expr), ctx)
    return [int(s) for s in value]


def discard_complete(state: Any) -> bool:
    done = state.mech.get("discarded", {})
    params = _current_phase(state).get("params", {})
    return bool(done) and all(bool(done.get(s)) for s in _active_seats(state, params))


def legal_discard_moves(state: Any, phase: dict[str, Any]) -> list[dict[str, Any]]:
    params = phase.get("params", {})
    n = _count(state, params)
    done = state.mech.get("discarded", {})
    moves: list[dict[str, Any]] = []
    for seat in _active_seats(state, params):
        if done.get(seat):
            continue
        hand = list(state.zones.cards_of("hand", seat))
        if n == 1:
            moves.extend({"seat": seat, "discard": c} for c in hand)
        elif n == 2:
            for i, a in enumerate(hand):
                for b in hand[i + 1 :]:
                    moves.append({"seat": seat, "discard": [a, b]})
        else:
            from itertools import combinations

            for combo in combinations(hand, n):
                moves.append({"seat": seat, "discard": list(combo)})
    return moves


def apply_discard_move(state: Any, move: dict[str, Any], rng: Any) -> Any:
    params = _current_phase(state).get("params", {})
    seat = int(move["seat"])
    cards = move["discard"]
    cards = [cards] if isinstance(cards, str) else list(cards)
    zones = state.zones
    hand = zones.get("hand", seat).remove_all(tuple(cards))
    zones = zones.put("hand", seat, hand)
    # Ninety-Nine (0025): `toSeat` names a seat-scoped destination zone — the
    # discarded cards go to the ACTING seat's own zone (each seat's bid-cards
    # live in its own face-down zone, the bid derived from that composition).
    # Without `toSeat` the destination is the shared zone (the crib default).
    to_seat = params.get("toSeat")
    dest_zone = params.get("to", "crib")
    if to_seat == "seat" or to_seat == dest_zone:
        dest_owner: Any = seat
    else:
        dest_owner = None
    dest = zones.get(dest_zone, dest_owner)
    zones = zones.put(dest_zone, dest_owner, dest.extend(tuple(cards), False))
    # Piquet (decision 0056): replaceFrom draws the same number of cards back
    # from the talon (the source zone), so the hand size is restored.
    replace_from = params.get("replaceFrom")
    if replace_from:
        source, after = zones.get(replace_from, None).take_top(len(cards))
        zones = zones.put(replace_from, None, source)
        hand = zones.get("hand", seat)
        zones = zones.put("hand", seat, hand.extend(after, True))
    done = dict(state.mech.get("discarded", {}))
    done[seat] = True
    state = replace(state, zones=zones, mech={**state.mech, "discarded": done})
    state = replace(
        state, log=state.log + ({"event": "discard", "seat": seat, "count": len(cards)},)
    )
    return state


handler("exchange.discardTo")(legal_discard_moves)
applier("exchange.discardTo")(apply_discard_move)
