"""cribbage.* and count-play: pegging sequences, go, show scoring helpers."""

from __future__ import annotations

from dataclasses import replace
from itertools import combinations
from typing import Any

from .context import build_ctx
from .effects import _assign
from .engine import applier, handler
from .expr import evaluate_source
from .trick import _load_defs

_RANK_VALUES: dict[str, int] = {"A": 1, "J": 10, "Q": 10, "K": 10}


def _rank_value(card: str) -> int:
    rank = card[:2] if card.startswith("10") else card[0]
    if rank in _RANK_VALUES:
        return _RANK_VALUES[rank]
    try:
        return int(rank)
    except ValueError as e:
        raise ValueError(f"unknown card rank {rank!r}") from e


def peg_points(count: list[str] | tuple[str, ...]) -> int:
    """Pegging points for the current count run: 15s, pairs, runs of 3+."""
    total = sum(_rank_value(c) for c in count)
    points = 2 if total == 15 else 0
    values = sorted(_rank_value(c) for c in count)
    pairs = sum(1 for a, b in zip(values, values[1:], strict=False) if a == b)
    if pairs:
        points += 2 * pairs
    # runs: a consecutive window of distinct values covered by the count
    distinct = sorted(set(values))
    for n in range(len(distinct), 2, -1):
        window = distinct[len(distinct) - n :]
        if window == list(range(window[0], window[0] + n)) and all(v in window for v in values):
            points += n
            break
    if total == 31:
        points += 2
    return points


def hand_score(
    cards: list[str] | tuple[str, ...], starter: str | None = None, is_crib: bool = False
) -> int:
    """Show scoring: 15s ×2, pairs ×2, runs ×length, flush 4/5, his nob."""
    pool = list(cards) + ([starter] if starter else [])
    points = 0
    values = sorted(_rank_value(c) for c in pool)
    for n in (2, 3, 4, 5):
        for combo in combinations(values, n):
            if sum(combo) == 15:
                points += 2
    pairs = sum(1 for a, b in zip(values, values[1:], strict=False) if a == b)
    points += 2 * pairs
    # runs: longest first, each maximal run scores its length once
    for n in (5, 4, 3):
        found = False
        for combo in combinations(range(len(pool)), n):
            vals = sorted(values[i] for i in combo)
            if vals == list(range(vals[0], vals[0] + n)):
                points += n
                found = True
        if found:
            break
    # flush: all non-starter cards one suit; a crib needs all five
    suits = {c[-1] for c in cards}
    if len(suits) == 1:
        if is_crib:
            if starter and starter[-1] in suits:
                points += 5
        else:
            points += 4
            if starter and starter[-1] in suits:
                points += 1
    # his nob: jack of the starter's suit held in hand
    if starter and any(c[:-1] == "J" and c[-1] == starter[-1] for c in cards):
        points += 1
    return points


def _turn(state: Any) -> int:
    return int(state.mech.get("count_turn", -1))


def count_play_done(state: Any) -> bool:
    """Pegging continues until every hand is empty."""
    return all(len(state.zones.cards_of("hand", s)) == 0 for s in range(state.num_seats))


def on_phase_enter(state: Any) -> Any:
    """Initialize the pegging count: clear the run, set the first player."""
    from .engine import _current_phase

    params = dict(_current_phase(state).get("params", {}))
    expr = params.get("firstPlayer", "dealer")
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    first = int(evaluate_source(str(expr), ctx))
    zones = state.zones
    zones = zones.put("count", None, type(zones.get("count", None))((), ()))
    state = replace(
        state, zones=zones, trick=(), mech={**state.mech, "count_turn": first, "count_go": False}
    )
    return state


def legal_count_moves(state: Any, phase: dict[str, Any]) -> list[dict[str, Any]]:
    params = phase.get("params", {})
    limit = int(params.get("limit", 31))
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    count = list(state.zones.cards_of("count", None))
    total = sum(_rank_value(c) for c in count)
    turn = _turn(state)
    if turn < 0:
        return []
    hand = list(state.zones.cards_of("hand", turn))
    playable = [c for c in hand if total + _rank_value(c) <= limit]
    moves: list[dict[str, Any]] = [{"seat": turn, "play": c} for c in playable]
    if not playable and not state.mech.get("count_go"):
        moves.append({"seat": turn, "call": "go"})
    return moves


def apply_count_move(state: Any, move: dict[str, Any], rng: Any) -> Any:
    from .engine import _current_phase

    phase = _current_phase(state)
    params = phase.get("params", {})
    seat = int(move["seat"])
    if move.get("call") == "go":
        state = replace(state, mech={**state.mech, "count_go": True})
        state = replace(state, log=state.log + ({"event": "go", "seat": seat},))
        return _advance_count_turn(state, params)
    card = str(move["play"])
    zones = state.zones
    zones = zones.put("count", None, zones.get("count", None).add(card, True))
    hand = zones.get("hand", seat)
    zones = zones.put("hand", seat, hand.remove_all((card,)))
    state = replace(state, zones=zones, trick=state.trick + ((seat, card),))
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    from .expr import EvalContext

    base = ctx.lookup
    ctx = EvalContext(lookup=lambda n: seat if n == "seat" else base(n), functions=ctx.functions)
    award = params.get("award", "match.score[seat]")
    expr = params.get("pointsOnPlay")
    if expr:
        points = int(evaluate_source(str(expr), ctx))
        if points:
            state = _assign(state, award, points, ctx, add=True)
            state = replace(
                state, log=state.log + ({"event": "peg", "seat": seat, "points": points},)
            )
    go = params.get("go", {})
    count = list(state.zones.cards_of("count", None))
    total = sum(_rank_value(c) for c in count)
    if go and total == int(params.get("limit", 31)):
        pts = int(go.get("exactLimitPoints", 2))
        state = _assign(state, award, pts, ctx, add=True)
    return _advance_count_turn(state, params)


def _advance_count_turn(state: Any, params: dict[str, Any]) -> Any:
    n = state.num_seats
    turn = _turn(state)
    limit = int(params.get("limit", 31))
    state = replace(state, mech={**state.mech, "count_turn": (turn + 1) % n, "count_go": False})
    if _all_stuck(state, limit):
        # Nobody can play on the current count: settle the run. The run's cards
        # go to their per-seat pegged home (the rules' `to: pegged`), then the
        # shared count view clears — the transfer happens once per card.
        state = _settle_go(state, params, params.get("go", {}))
        zones = state.zones
        count = zones.get("count", None)
        for played_seat, played_card in state.trick:
            peg_zone = zones.get("pegged", int(played_seat))
            zones = zones.put("pegged", int(played_seat), peg_zone.add(played_card, True))
        zones = zones.put("count", None, type(count)((), ()))
        state = replace(state, zones=zones, trick=())
        # the last to table a card in the run leads again
        if state.trick or state.log:
            last_play = [e for e in state.log if e.get("event") == "play"]
            if last_play:
                state = replace(
                    state, mech={**state.mech, "count_turn": int(last_play[-1]["seat"])}
                )
    if all(len(state.zones.cards_of("hand", s)) == 0 for s in range(n)):
        state = replace(state, phase_index=len(state.ruleset["phases"]))
    return state


def _all_stuck(state: Any, limit: int) -> bool:
    count = list(state.zones.cards_of("count", None))
    total = sum(_rank_value(c) for c in count)
    for s in range(state.num_seats):
        hand = list(state.zones.cards_of("hand", s))
        if any(total + _rank_value(c) <= limit for c in hand):
            return False
    return True


def _settle_go(state: Any, params: dict[str, Any], go: dict[str, Any]) -> Any:
    """When all hands are empty, the last card played scores its point."""
    hands = [len(state.zones.cards_of("hand", s)) for s in range(state.num_seats)]
    if any(hands) or state.mech.get("go_settled"):
        return state
    last = state.trick[-1] if state.trick else None
    if last is None:
        return state
    pts = int(go.get("lastCardPoints", 1))
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    from .expr import EvalContext

    base = ctx.lookup
    last_seat = int(last[0])
    ctx = EvalContext(
        lookup=lambda n: last_seat if n == "seat" else base(n), functions=ctx.functions
    )
    state = _assign(state, params.get("award", "match.score[seat]"), pts, ctx, add=True)
    return replace(state, mech={**state.mech, "go_settled": True})


handler("count-play")(legal_count_moves)
applier("count-play")(apply_count_move)
