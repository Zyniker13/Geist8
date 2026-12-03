"""Effect execution: the small effect language (set/add/if/let/forEach/move)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import Any

from .expr import EvalContext, evaluate
from .state import Card, GameState, Zones


def run_effects(state: GameState, effects: list[Any], ctx: EvalContext) -> GameState:
    for e in effects:
        state = _run_one(state, e, ctx)
    return state


def _run_one(state: GameState, e: Any, ctx: EvalContext) -> GameState:
    if not isinstance(e, dict):
        return state
    if "note" in e and len(e) == 1:
        return state
    if "let" in e:
        value = evaluate(e["be"], ctx)
        ctx.functions[e["let"]] = _const(value)
        return state
    if "if" in e:
        if _truthy(evaluate(e["if"], ctx)):
            return run_effects(state, e.get("then", []), ctx)
        return run_effects(state, e.get("else", []), ctx)
    if "forEach" in e:
        return _for_each(state, e, ctx)
    if "for" in e and "in" in e:
        return _for_in(state, e, ctx)
    if "set" in e:
        return _assign(state, e["set"], evaluate(e["to"], ctx), ctx, add=False)
    if "add" in e:
        return _assign(state, e["add"], evaluate(e.get("value", 0), ctx), ctx, add=True)
    if "move" in e:
        return _move(state, e["move"], ctx)
    return state


def _const(value: Any) -> Any:
    def fn(*_args: Any) -> Any:
        return value

    return fn


def _truthy(v: Any) -> bool:
    return bool(v) if not isinstance(v, str) else len(v) > 0


def _for_each(state: GameState, e: Mapping[str, Any], ctx: EvalContext) -> GameState:
    what = e["forEach"]
    if what == "seat":
        seats = range(state.num_seats)
    elif what == "team":
        seats = range(state.num_teams)
    else:
        raise ValueError(f"unknown forEach target {what!r}")
    for i in seats:
        inner = _bind(ctx, what, i)
        state = run_effects(state, list(e.get("do", [])), inner)
    return state


def _for_in(state: GameState, e: Mapping[str, Any], ctx: EvalContext) -> GameState:
    iterable = evaluate(e["in"], ctx)
    for item in iterable:
        inner = _bind(ctx, str(e["for"]), item)
        state = run_effects(state, list(e.get("do", [])), inner)
    return state


def _bind(ctx: EvalContext, name: str, value: Any) -> EvalContext:
    return EvalContext(
        lookup=lambda n: value if n == name else ctx.lookup(n), functions=ctx.functions
    )


def _assign(state: GameState, addr: Any, value: Any, ctx: EvalContext, add: bool) -> GameState:
    """set/add to a variable address like match.score[s] or deal.trump."""
    from .expr import parse

    node = addr if isinstance(addr, tuple) else parse(addr)
    return _assign_node(state, node, value, ctx, add)


def _assign_node(state: GameState, node: Any, value: Any, ctx: EvalContext, add: bool) -> GameState:
    if node[0] != "member":
        raise ValueError(f"assignment target must be a variable address, got {node!r}")
    prefix = node[1][1] if node[1][0] == "name" else None
    name = node[2]
    if prefix in ("match", "deal"):
        scope = "match" if prefix == "match" else "deal"
        table = dict(state.vars[scope].get(name, {}))
        key = 0
        old = table.get(key, 0)
        table[key] = old + value if add else value
        vars_ = dict(state.vars)
        vars_[scope] = {**vars_[scope], name: table}
        return replace(state, vars=vars_)
    if prefix in ("seat", "team"):
        # index expr inside [...]: seat/team vars store per-seat/team tables
        scope = "seat" if prefix == "seat" else "team"
        idx = _index_value(state, node, ctx)
        table = dict(state.vars[scope].get(name, {}))
        old = table.get(idx, 0)
        table[idx] = old + value if add else value
        vars_ = dict(state.vars)
        vars_[scope] = {**vars_[scope], name: table}
        return replace(state, vars=vars_)
    raise ValueError(f"unknown assignment prefix {prefix!r}")


def _index_value(state: GameState, node: Any, ctx: EvalContext) -> Any:
    """Extract the seat/team key from an ('index', base, idx) node."""
    idx_node = node[1][2]
    return evaluate(idx_node, ctx)


def _move(state: GameState, move: Mapping[str, Any], ctx: EvalContext) -> GameState:
    zones = state.zones
    from_zone = move["from"]
    to_zone = move["to"]
    cards_spec = move.get("cards", "all")
    if cards_spec == "all":
        cards: tuple[Card, ...] = zones.cards_of(from_zone, _owner_of(move, ctx, zones, "from"))
    else:
        cards = _selected_cards(state, move, ctx)
    # toSeat/toTeam target
    if "toSeat" in move:
        seat = evaluate(_parse(move["toSeat"]), ctx)
        dest_owner: Any = int(seat)
    elif "toTeam" in move:
        team = evaluate(_parse(move["toTeam"]), ctx)
        dest_owner = int(team)
    else:
        dest_owner = _owner_of(move, ctx, zones, "to")
    src_owner = _owner_of(move, ctx, zones, "from")
    taken = zones.get(from_zone, src_owner)
    remaining = taken.remove_all(cards)
    zones = zones.put(from_zone, src_owner, remaining)
    zones = zones.put(to_zone, dest_owner, zones.get(to_zone, dest_owner).extend(cards, True))
    return replace(state, zones=zones)


def _owner_of(move: Mapping[str, Any], ctx: EvalContext, zones: Zones, side: str) -> Any:
    key = f"{'from' if side == 'from' else 'to'}Seat"
    if key in move:
        return int(evaluate(_parse(move[key]), ctx))
    key_t = f"{'from' if side == 'from' else 'to'}Team"
    if key_t in move:
        return int(evaluate(_parse(move[key_t]), ctx))
    return None


def _selected_cards(
    state: GameState, move: Mapping[str, Any], ctx: EvalContext
) -> tuple[Card, ...]:
    spec = move.get("cards", "all")
    if spec == "all":
        return state.zones.cards_of(move["from"], _owner_of(move, ctx, state.zones, "from"))
    if isinstance(spec, str) and spec.startswith("top("):
        n = int(spec[4:-1])
        return state.zones.cards_of(move["from"], _owner_of(move, ctx, state.zones, "from"))[-n:]
    if isinstance(spec, str) and spec.startswith("playedBy("):
        seat = evaluate(_parse(spec[len("playedBy(") : -1]), ctx)
        return state.zones.cards_of("trick", None)[:0] + tuple(
            c for s, c in state.trick if s == int(seat)
        )
    raise ValueError(f"unknown cards selector {spec!r}")


def _parse(src: str) -> Any:
    from .expr import parse

    return parse(src)
