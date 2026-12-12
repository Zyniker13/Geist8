"""Effect execution: the small effect language (set/add/if/let/forEach/move)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import Any

from .expr import EvalContext, evaluate, evaluate_source
from .state import Card, GameState, Zones


def run_effects(state: GameState, effects: list[Any], ctx: EvalContext) -> GameState:
    for e in effects:
        before = state
        state = _run_one(state, e, ctx)
        # Effects rewrite the state; the next effect's reads must see the
        # rewrite (a score phase that sets dealPoints then adds it to the
        # match score reads its own write). Rebuild-time views close over
        # the build state, so re-target the shared context instead of
        # rebuilding it — a `let` bound earlier in the list must stay
        # visible to its siblings.
        if state is not before and ctx.refresh is not None:
            ctx.refresh(state)
    return state


def _run_one(state: GameState, e: Any, ctx: EvalContext) -> GameState:
    if not isinstance(e, dict):
        return state
    if "note" in e and len(e) == 1:
        return state
    if "let" in e:
        value = _eval(e["be"], ctx)
        # let-bindings live in the lookup chain (bare names read the value);
        # ctx.functions is for callable defs only. A let has no body of its
        # own, so the binding must stay visible to the SIBLING effects that
        # follow — rebind on the shared ctx object (a later `for` binder
        # chains on top of it, so scoping stays correct). A repeated let of
        # the same name simply overwrites, which is the DSL's shadowing
        # semantics. Golf previously scored every seat 0 because the for
        # binder wrapped a snapshot lookup that no longer saw `s`.
        name = e["let"]
        outer = ctx.lookup
        ctx.lookup = lambda n: value if n == name else outer(n)
        return state
    if "if" in e:
        if _truthy(_eval(e["if"], ctx)):
            return run_effects(state, e.get("then", []), ctx)
        return run_effects(state, e.get("else", []), ctx)
    if "forEach" in e:
        return _for_each(state, e, ctx)
    if "for" in e and "in" in e:
        return _for_in(state, e, ctx)
    if "for" in e and isinstance(e["for"], str) and " in " in e["for"]:
        binder, _, src = e["for"].partition(" in ")
        return _for_in(state, {"for": binder, "in": src, "do": e.get("do", [])}, ctx)
    if "for" in e and isinstance(e["for"], str) and "in" in e:
        # {for: p, in: s, do: [...]} — two keys instead of the joined form.
        return _for_in(state, e, ctx)
    if "set" in e:
        return _assign(state, e["set"], _eval(e["to"], ctx), ctx, add=False)
    if "add" in e:
        return _assign(state, e["add"], _eval(e.get("value", 0), ctx), ctx, add=True)
    if "move" in e:
        return _move(state, e["move"], ctx)
    return state


def _eval(src: Any, ctx: EvalContext) -> Any:
    """Effect values are DSL source strings (or pre-parsed nodes)."""
    if isinstance(src, tuple):
        return evaluate(src, ctx)
    return evaluate_source(str(src), ctx)


def _const(value: Any) -> Any:
    def fn(*_args: Any) -> Any:
        return value

    return fn


def _truthy(v: Any) -> bool:
    return bool(v) if not isinstance(v, str) else len(v) > 0


def _for_each(state: GameState, e: Mapping[str, Any], ctx: EvalContext) -> GameState:
    what = e["forEach"]
    # The binder name is what follows "forEach": either a target word ("seat",
    # "team") with the conventional loop name 's'/'t', or the loop name itself
    # ("s", "t") as briscola writes it.
    if what == "seat":
        seats, name = range(state.num_seats), "s"
    elif what == "team":
        seats, name = range(state.num_teams), "t"
    else:
        # what IS the binder name; decide the domain by name
        if what in ("s", "seat_", "p"):
            seats, name = range(state.num_seats), what
        elif what in ("t", "team_", "grp"):
            seats, name = range(state.num_teams), what
        else:
            raise ValueError(f"unknown forEach target {what!r}")
    for i in seats:
        inner = _bind(ctx, name, i)
        state = run_effects(state, list(e.get("do", [])), inner)
    return state


def _for_in(state: GameState, e: Mapping[str, Any], ctx: EvalContext) -> GameState:
    iterable = _eval(e["in"], ctx)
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
    from .expr import evaluate_source, parse

    if isinstance(addr, tuple):
        node = addr
    else:
        node = parse(addr)
    if not isinstance(node, tuple):
        # string sources parsed lazily elsewhere; fall back to source eval
        value = evaluate_source(str(addr), ctx)
        raise ValueError(f"assignment target {addr!r} is not an address")
    return _assign_node(state, node, value, ctx, add)


def _assign_node(state: GameState, node: Any, value: Any, ctx: EvalContext, add: bool) -> GameState:
    # Targets come in two shapes:
    #   match.x / deal.x        -> ('member', ('name', scope), x)
    #   match.x[k] / seat.x[s]  -> ('index', ('member', ('name', scope), x), key)
    idx_node = None
    if node[0] == "index":
        node, idx_node = node[1], node[2]
        indexed = True
    else:
        indexed = False
    if node[0] != "member" or node[1][0] != "name":
        raise ValueError(f"assignment target must be a variable address, got {node!r}")
    prefix = node[1][1]
    name = node[2]
    scope = state.var_scope.get(name, "match" if prefix == "match" else "deal")
    if scope in ("match", "deal"):
        table = dict(state.vars[scope].get(name, {}))
        key = 0
        old = table.get(key)
        if old is None:
            old = 0
        table[key] = old + value if add else value
        vars_ = dict(state.vars)
        vars_[scope] = {**vars_[scope], name: table}
        return replace(state, vars=vars_)
    # seat/team scoped: needs the index (the [...e...] in the address)
    if not indexed or idx_node is None:
        raise ValueError(f"scoped var {name!r} needs an index")
    idx = evaluate(idx_node, ctx)
    keys = list(idx) if isinstance(idx, (list, tuple)) else [idx]
    table = dict(state.vars[scope].get(name, {}))
    for k in keys:
        old = table.get(k)
        if old is None:
            old = 0
        table[k] = old + value if add else value
    vars_ = dict(state.vars)
    vars_[scope] = {**vars_[scope], name: table}
    return replace(state, vars=vars_)


def _index_value(state: GameState, node: Any, ctx: EvalContext) -> Any:
    """Evaluate the index of an ('index', base, idx) node (node = member part)."""
    idx_node = node[2]
    return evaluate(idx_node, ctx)


def _move(state: GameState, move: Mapping[str, Any], ctx: EvalContext) -> GameState:
    zones = state.zones
    from_zone, src_owner = _move_zone(state, move, move["from"], ctx, "from")
    to_zone, dest_owner = _move_zone(state, move, move["to"], ctx, "to")
    cards_spec = move.get("cards", "all")
    if cards_spec == "all":
        cards: tuple[Card, ...] = zones.cards_of(from_zone, src_owner)
    else:
        cards = _selected_cards(state, move, ctx, from_zone, src_owner)
    taken = zones.get(from_zone, src_owner)
    remaining = taken.remove_all(cards)
    zones = zones.put(from_zone, src_owner, remaining)
    dest = zones.get(to_zone, dest_owner)
    at = move.get("at")
    if at == "bottom":
        # Put the cards under the pile (the bottom of the list).
        dest = type(dest)(cards + dest.cards, (True,) * len(cards) + dest.faces)
    else:
        dest = dest.extend(cards, True)
    zones = zones.put(to_zone, dest_owner, dest)
    return replace(state, zones=zones)


def _move_zone(
    state: GameState, move: Mapping[str, Any], spec: Any, ctx: EvalContext, side: str
) -> tuple[str, Any]:
    """Resolve a move from/to zone spec to (zone_id, owner).

    turn-play (audited catalogue) extends the zone id with:
    - {zone, seat}: that seat's zone (seat-scoped) or the shared zone;
    - {ref, seat?}: an expression yielding a zone id.
    A bare zone id keeps the pre-turn-play behaviour: toSeat/toTeam win, then
    seat-scoped → the player on turn, shared → None.
    """
    if isinstance(spec, dict):
        if "ref" in spec:
            zid = str(evaluate(_parse(spec["ref"]), ctx))
            if "seat" in spec:
                return zid, int(evaluate(_parse(spec["seat"]), ctx))
            return zid, None if state.zones.scopes.get(zid) != "seat" else _turn_seat(state, ctx)
        if "zone" in spec:
            zid = str(spec["zone"])
            if "seat" in spec:
                return zid, int(evaluate(_parse(spec["seat"]), ctx))
            return zid, None if state.zones.scopes.get(zid) != "seat" else _turn_seat(state, ctx)
    # A bare zone id: toSeat/toTeam win, else the scoped owner.
    zid = str(spec)
    owner = _owner_of(move, ctx, state.zones, side)
    if owner is None and state.zones.scopes.get(zid) == "seat":
        owner = _turn_seat(state, ctx)
    return zid, owner


def _turn_seat(state: GameState, ctx: EvalContext) -> int:
    try:
        return int(ctx.lookup("seat"))
    except Exception:
        return 0


def _owner_of(move: Mapping[str, Any], ctx: EvalContext, zones: Zones, side: str) -> Any:
    key = f"{'from' if side == 'from' else 'to'}Seat"
    if key in move:
        return int(evaluate(_parse(move[key]), ctx))
    key_t = f"{'from' if side == 'from' else 'to'}Team"
    if key_t in move:
        return int(evaluate(_parse(move[key_t]), ctx))
    return None


def _selected_cards(
    state: GameState,
    move: Mapping[str, Any],
    ctx: EvalContext,
    from_zone: str | None = None,
    src_owner: Any = None,
) -> tuple[Card, ...]:
    spec = move.get("cards", "all")
    zone: str = from_zone if from_zone is not None else move["from"]
    owner = src_owner if src_owner is not None else _owner_of(move, ctx, state.zones, "from")
    if spec == "all":
        return state.zones.cards_of(zone, owner)
    if isinstance(spec, str) and spec.startswith("top("):
        # top(n) with a literal, or top(<expr>) with an evaluated count
        # (the audited catalogue deals `top(seats().size() == 2 ? 7 : 5)`).
        inner = spec[4:-1]
        try:
            n = int(inner)
        except ValueError:
            n = int(evaluate(_parse(inner), ctx))
        return state.zones.cards_of(zone, owner)[-n:]
    if isinstance(spec, str) and spec.startswith("playedBy("):
        seat = evaluate(_parse(spec[len("playedBy(") : -1]), ctx)
        return state.zones.cards_of("trick", None)[:0] + tuple(
            c for s, c in state.trick if s == int(seat)
        )
    # Decision 0049 (Brisca seven exchange): `where(c, <expr>)` selects the
    # cards of the source zone matching a predicate — a specific card by
    # rank/suit (e.g. the seven of trump), which the all/top/playedBy
    # selectors cannot name.
    if isinstance(spec, str) and spec.startswith("where("):
        return _selected_where(state, move, ctx, spec)
    # turn-play (audited catalogue): a move's `cards` may name a bound
    # selection — `picked.card` (a single card or a list) or `chosen.x`.
    if isinstance(spec, str) and (spec.startswith("picked.") or spec.startswith("chosen.")):
        prefix, _, name = spec.partition(".")
        table = ctx.lookup(prefix)
        val = table.get(name) if isinstance(table, dict) else None
        if val is None:
            raise ValueError(f"cards selector {spec!r} bound to nothing")
        if isinstance(val, str):
            return (val,)
        if isinstance(val, (list, tuple)):
            return tuple(val)
        raise ValueError(f"cards selector {spec!r} resolved to {val!r}")
    # turn-play (audited catalogue): `shuffled(...)`, `reversed(...)`, or any
    # expression that yields a card or a list of cards (e.g.
    # `shuffled(zone('discard').filter(c, c != top))`).
    if isinstance(spec, str):
        # `all` names the source zone's whole card list (russian-bank writes
        # `reversed(all)` and `cards: "all"`); resolve it against the move's
        # from-zone before falling through to expression evaluation. The
        # wrappers recurse into `_eval_cards_expr`, so `all` inside one is
        # resolved there too.
        if spec.strip() == "all":
            return tuple(state.zones.cards_of(zone, owner))
        for wrapper in ("shuffled(", "reversed("):
            if spec.startswith(wrapper) and spec.endswith(")"):
                inner = _eval_cards_expr(state, move, ctx, spec[len(wrapper) : -1], zone, owner)
                if wrapper == "reversed(":
                    return tuple(reversed(inner))
                import random as _random

                out = list(inner)
                _random.Random().shuffle(out)
                return tuple(out)
        val = _eval_cards_expr(state, move, ctx, spec, zone, owner)
        if isinstance(val, str):
            return (val,)
        if isinstance(val, (list, tuple)):
            return tuple(val)
    raise ValueError(f"unknown cards selector {spec!r}")


def _eval_cards_expr(
    state: GameState,
    move: Mapping[str, Any],
    ctx: EvalContext,
    src: str,
    zone: str,
    owner: Any,
) -> Any:
    """Evaluate a cards expression. `zone(...)`/`top` resolve against the
    move's source zone when the expression names it implicitly. A bare `all`
    inside a wrapper (`reversed(all)`) names the source zone's whole card
    list, so it is resolved here before expression evaluation."""
    from .expr import evaluate_source

    if src.strip() == "all":
        return tuple(state.zones.cards_of(zone, owner))
    return evaluate_source(src, ctx)


def _selected_where(
    state: GameState, move: Mapping[str, Any], ctx: EvalContext, spec: str
) -> tuple[Card, ...]:
    """Select a zone's cards matching `where(c, expr)` (decision 0049)."""
    from .expr import evaluate_source

    body = spec[len("where(") : -1]
    # Split the binder name from the expression at the first comma.
    binder, _, expr = body.partition(",")
    binder = binder.strip()
    expr = expr.strip()
    from .expr import EvalContext as _EvalContext

    base = ctx.lookup

    out: list[Card] = []
    for card in state.zones.cards_of(move["from"], _owner_of(move, ctx, state.zones, "from")):

        def make_lookup(_c: Card = card) -> Any:
            def lookup(n: str) -> Any:
                return _c if n == binder else base(n)

            return lookup

        inner = _EvalContext(
            lookup=make_lookup(),
            functions=ctx.functions,
        )
        if _truthy(evaluate_source(expr, inner)):
            out.append(card)
    return tuple(out)


def _parse(src: str) -> Any:
    from .expr import parse

    return parse(src)
