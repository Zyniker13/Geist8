"""turn-play: the general turn mechanic the audited catalogue (decision 0046)
rewrote 27 rulesets onto.

A turn-play phase is a loop over seats. Each turn walks a list of `steps`;
each step offers a list of `actions`; the player on turn chooses one available
action, the action's `pick`/`choose` selections are bound as `picked.<as>` /
`chosen.<as>`, its `effects` run, then `afterAction` runs, then `then` decides
what happens next (nextStep / repeatStep / endTurn / extraTurn / endPhase).

The contract is `inputs-audit-20261212/docs/mechanics/turn-play.md`. This is a
reference implementation: it follows the contract, and where the contract is
ambiguous it follows the ruleset (the contract's own note: "If the engine does
it differently, the rulesets must follow the engine").

Mechanic state lives in `mech["turn_play"]`:
    {"seat": int, "step": int, "done": bool}
"""

from __future__ import annotations

import itertools
import random
from collections.abc import Mapping
from dataclasses import replace
from typing import Any

from .context import build_ctx
from .effects import run_effects
from .engine import applier, handler
from .expr import EvalContext, evaluate_source
from .state import Card, GameState
from .trick import _load_defs

_MECH = "turn-play"

# Cap on the number of pick selections enumerated per action, so a
# combinatorial pick (e.g. "any 5 cards") stays bounded and deterministic.
_MAX_PICKS = 64


def _ctx(state: GameState) -> tuple[GameState, EvalContext]:
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    return state, ctx


def _eval(src: Any, ctx: EvalContext) -> Any:
    if isinstance(src, tuple):
        from .expr import evaluate

        return evaluate(src, ctx)
    return evaluate_source(str(src), ctx)


def _truthy(v: Any) -> bool:
    from .effects import _truthy as t

    return t(v)


def _params(state: GameState, phase: dict[str, Any]) -> dict[str, Any]:
    return phase.get("params", {}) or {}


def _tp(state: GameState) -> dict[str, Any]:
    return dict(state.mech.get("turn_play") or {})


def _set_tp(state: GameState, **kw: Any) -> GameState:
    tp = {**_tp(state), **kw}
    return replace(state, mech={**state.mech, "turn_play": tp})


def on_phase_enter(state: GameState) -> GameState:
    """Initialise the turn loop: first player, step 0, not done."""
    phase = state.ruleset["phases"][state.phase_index]
    params = _params(state, phase)
    state, ctx = _ctx(state)
    expr = str(params.get("firstPlayer", "left(dealer, 1)"))
    try:
        first = int(_eval(expr, ctx))
    except Exception:
        first = (state.dealer + 1) % state.num_seats
    return _set_tp(state, seat=first % state.num_seats, step=0, done=False)


def _active_seats(state: GameState, params: dict[str, Any]) -> list[int]:
    if "activeSeats" in params:
        state, ctx = _ctx(state)
        try:
            val = _eval(params["activeSeats"], ctx)
            return [int(s) for s in val]
        except Exception:
            pass
    return list(range(state.num_seats))


def _next_seat(state: GameState, params: dict[str, Any], seat: int) -> int:
    if "nextPlayer" in params:
        state, ctx = _ctx(state)
        ctx.lookup = _chain(ctx.lookup, "seat", seat)
        try:
            return int(_eval(params["nextPlayer"], ctx)) % state.num_seats
        except Exception:
            pass
    return (seat + 1) % state.num_seats


def _chain(base: Any, name: str, value: Any) -> Any:
    return lambda n: value if n == name else base(n)


# ---------------------------------------------------------------- zones/owner


def _zone_owner(state: GameState, spec: Any, turn: int) -> Any:
    """Resolve a move/pick `from`/`to` zone spec to (zone_id, owner).

    - a zone id string: seat-scoped → the player on turn; shared → None.
    - {zone, seat}: that seat's zone (seat-scoped) or the shared zone.
    - {ref, seat?}: an expression yielding a zone id.
    """
    if isinstance(spec, str):
        owner = turn if state.zones.scopes.get(spec) == "seat" else None
        return spec, owner
    if isinstance(spec, dict):
        if "ref" in spec:
            state, ctx = _ctx(state)
            zid = str(_eval(spec["ref"], ctx))
            if "seat" in spec:
                return zid, int(_eval(spec["seat"], ctx))
            return zid, None if state.zones.scopes.get(zid) != "seat" else turn
        if "zone" in spec:
            zid = str(spec["zone"])
            if "seat" in spec:
                state, ctx = _ctx(state)
                return zid, int(_eval(spec["seat"], ctx))
            return zid, None if state.zones.scopes.get(zid) != "seat" else turn
    raise ValueError(f"unknown zone spec {spec!r}")


def _resolve_zone(state: GameState, spec: Any, turn: int) -> tuple[str, Any]:
    zid, owner = _zone_owner(state, spec, turn)
    return str(zid), owner


# ---------------------------------------------------------------- card specs


def _rank_of(card: str) -> str:
    return card[:2] if card.startswith("10") else card[0]


def _cards_spec(
    state: GameState, spec: Any, zone_id: str, owner: Any, ctx: EvalContext, rng: random.Random
) -> tuple[Card, ...]:
    """Resolve a move `cards` selector to a tuple of cards."""

    zone = state.zones.get(zone_id, owner)
    if spec == "all":
        return zone.cards
    if isinstance(spec, str):
        if spec.startswith("top("):
            n = int(spec[4:-1])
            return zone.cards[-n:] if n else ()
        if spec.startswith("reversed("):
            inner = _cards_spec(state, spec[9:-1], zone_id, owner, ctx, rng)
            return tuple(reversed(inner))
        if spec.startswith("shuffled("):
            inner2: list[Card] = list(_cards_spec(state, spec[9:-1], zone_id, owner, ctx, rng))
            rng.shuffle(inner2)
            return tuple(inner2)
        if spec.startswith("playedBy("):
            seat = int(_eval(spec[10:-1], ctx))
            return tuple(c for s, c in state.trick if s == seat)
        # An expression yielding a card or a list of cards.
        val = _eval(spec, ctx)
        if isinstance(val, str):
            return (val,)
        if isinstance(val, (list, tuple)):
            return tuple(val)
        raise ValueError(f"cards spec {spec!r} resolved to {val!r}")
    if isinstance(spec, (list, tuple)):
        return tuple(spec)
    raise ValueError(f"unknown cards spec {spec!r}")


# ---------------------------------------------------------------- pick/choose


def _pick_candidates(
    state: GameState, entry: Mapping[str, Any], turn: int, ctx: EvalContext
) -> list[str]:
    """The cards a pick entry can draw from.

    `from` is a zone id, a list of zone ids (spite-and-malice picks from the
    hand, payoff and the four tableau piles at once), or a {zone, seat} /
    {ref} spec.
    """
    frm = entry.get("from")
    if isinstance(frm, (list, tuple)):
        cards: list[str] = []
        for zid in frm:
            zone_id, owner = _zone_owner(state, zid, turn)
            cards.extend(state.zones.cards_of(zone_id, owner))
    else:
        zone_id, owner = _zone_owner(state, frm, turn)
        cards = list(state.zones.cards_of(zone_id, owner))
    where = entry.get("where")
    if where:
        out = []
        for c in cards:
            inner = EvalContext(lookup=_chain(ctx.lookup, "c", c), functions=ctx.functions)
            if _truthy(_eval(where, inner)):
                out.append(c)
        cards = out
    return cards


def _enumerate_picks(
    state: GameState,
    picks: list[Mapping[str, Any]],
    turn: int,
    ctx: EvalContext,
) -> list[dict[str, Any]]:
    """All legal selections for a step's pick list (capped deterministically).

    Each pick entry contributes one name (`picked.<as>`); the selection is a
    dict of name → card or list of cards. Returns a list of selections; an
    empty list means the action has no legal selection.
    """
    per_entry: list[list[Any]] = []
    for entry in picks:
        cards = _pick_candidates(state, entry, turn, ctx)
        count = entry.get("count")
        lo = entry.get("min", 1 if count is not None else 1)
        hi = entry.get("max", count if count is not None else 1)
        lo = int(lo)
        hi = int(hi) if count is not None else int(hi)
        valid = entry.get("valid")
        if lo == 1 and hi == 1 and count is None:
            # Single card (or the default): each candidate is one option.
            opts: list[Any] = list(cards)
        elif lo == hi:
            opts = [tuple(combo) for combo in itertools.combinations(cards, lo)]
        else:
            opts = []
            for k in range(lo, hi + 1):
                opts.extend(tuple(combo) for combo in itertools.combinations(cards, k))
        if valid:
            kept = []
            for o in opts:
                cards_sel = list(o) if isinstance(o, tuple) else [o]
                inner = EvalContext(
                    lookup=_chain(ctx.lookup, "cards", cards_sel), functions=ctx.functions
                )
                if _truthy(_eval(valid, inner)):
                    kept.append(o)
            opts = kept
        if not opts:
            return []
        per_entry.append(opts)
    # Cartesian product across entries, capped.
    combos = list(itertools.product(*per_entry))
    if len(combos) > _MAX_PICKS:
        combos = combos[:_MAX_PICKS]
    out = []
    for combo in combos:
        sel: dict[str, Any] = {}
        for entry, val in zip(picks, combo, strict=True):
            name = str(entry.get("as", "card"))
            count = entry.get("count")
            if isinstance(val, tuple):
                # count: 1 binds a single card (the contract: "With count: 1
                # the name is a single card"); any other count binds a list.
                sel[name] = val[0] if (count == 1 and len(val) == 1) else list(val)
            else:
                sel[name] = val
        out.append(sel)
    return out


def _choose_candidates(
    state: GameState, entry: Mapping[str, Any], turn: int, ctx: EvalContext
) -> list[Any]:
    typ = str(entry.get("type", "enum"))
    of = entry.get("of")
    cands: list[Any]
    if typ == "suit":
        cands = [str(x) for x in of] if of else ["C", "D", "H", "S"]
    elif typ == "rank":
        if of is not None:
            cands = [str(x) for x in of]
        else:
            deck = state.ruleset.get("deck", {})
            from .state import deck_cards

            ranks = sorted(
                {card[:-1] if not card[:-1].isdigit() else card[:2] for card in deck_cards(deck)}
            )
            cands = ranks
    elif typ == "seat":
        cands = list(range(state.num_seats)) if of is None else [int(x) for x in of]
    elif typ == "zone":
        cands = list(state.zones.ids) if of is None else [str(x) for x in of]
    elif typ == "int":
        if isinstance(of, (list, tuple)) and len(of) == 2:
            cands = list(range(int(of[0]), int(of[1]) + 1))
        elif of is not None:
            cands = [int(x) for x in of]
        else:
            cands = []
    elif typ == "enum":
        cands = [str(x) for x in (of or [])]
    elif typ == "group":
        cands = []  # groups are zone-internal; not modelled for now
    else:
        cands = [str(x) for x in (of or [])]
    where = entry.get("where")
    if where:
        kept = []
        for x in cands:
            inner = EvalContext(lookup=_chain(ctx.lookup, "x", x), functions=ctx.functions)
            try:
                if _truthy(_eval(where, inner)):
                    kept.append(x)
            except Exception:
                # A where that reads an unbound selection (e.g.
                # `fitsC(picked.card, ...)` during choose enumeration, where no
                # pick is bound yet) simply does not select this candidate.
                continue
        cands = kept
    return cands


def _enumerate_chooses(
    state: GameState,
    chooses: list[Mapping[str, Any]],
    turn: int,
    ctx: EvalContext,
) -> list[dict[str, Any]]:
    """All legal selections for a step's choose list (capped deterministically).

    Entries are evaluated IN ORDER, and each entry's `where`/`min`/`max` may
    reference the names chosen by EARLIER entries (`chosen.from`): klondike's
    toColumn picks `from`, then `n` with max `zone(chosen.from).size()`, then
    `to` with a `where` over `chosen.from`. So each entry is evaluated against
    the partial selection built so far, and the product is over the per-entry
    options in order.
    """
    per_entry: list[list[Any]] = []
    chosen_so_far: dict[str, Any] = {}
    for entry in chooses:
        # Bind the earlier choices so this entry's where/min/max can read them.
        ctx_e = _bind_chosen(ctx, chosen_so_far)
        cands = _choose_candidates(state, entry, turn, ctx_e)
        lo = _choose_bound(entry.get("min"), 1, ctx_e)
        hi = _choose_bound(entry.get("max"), 1, ctx_e)
        if lo == 1 and hi == 1:
            opts: list[Any] = list(cands)
        else:
            opts = [tuple(combo) for combo in itertools.combinations(cands, lo)] if lo == hi else []
            if hi > lo:
                for k in range(lo + 1, hi + 1):
                    opts.extend(tuple(combo) for combo in itertools.combinations(cands, k))
        if not opts:
            return []
        per_entry.append(opts)
        # For each candidate of THIS entry, later entries' `where`/min/max may
        # read it (`chosen.from`). The product is over the per-entry option
        # lists, so a later entry's candidates depend on which earlier candidate
        # was taken: enumerate the product with backtracking instead of a flat
        # cross-product, evaluating each entry's candidates against the partial
        # selection taken so far.
        name = str(entry.get("as", "value"))
        chosen_so_far[name] = opts[0][0] if isinstance(opts[0], tuple) else opts[0]
    # Flat product fast path: only valid when no entry's candidates depend on
    # an earlier entry (the common case). Detect it by re-evaluating each
    # entry's candidates against EVERY partial selection of the earlier ones;
    # if any differ, fall back to the backtracking product.
    if _chooses_are_independent(chooses, per_entry, state, turn, ctx):
        combos = list(itertools.product(*per_entry))
    else:
        combos = _product_with_dependencies(chooses, state, turn, ctx)
    if len(combos) > _MAX_PICKS:
        combos = combos[:_MAX_PICKS]
    out = []
    for combo in combos:
        sel: dict[str, Any] = {}
        for entry, val in zip(chooses, combo, strict=True):
            name = str(entry.get("as", "value"))
            sel[name] = list(val) if isinstance(val, tuple) else val
        out.append(sel)
    return out


def _chooses_are_independent(
    chooses: list[Mapping[str, Any]],
    per_entry: list[list[Any]],
    state: GameState,
    turn: int,
    ctx: EvalContext,
) -> bool:
    """True when no entry's candidate list depends on an earlier entry's value.

    Re-evaluates each entry's candidates against the first partial selection
    (the one recorded during enumeration) and against a second partial
    selection (the last candidate of each earlier entry); if the candidate
    lists differ, the entry is dependent.
    """
    chosen_a: dict[str, Any] = {}
    chosen_b: dict[str, Any] = {}
    for entry, opts in zip(chooses, per_entry, strict=True):
        name = str(entry.get("as", "value"))
        chosen_a[name] = opts[0][0] if isinstance(opts[0], tuple) else opts[0]
        chosen_b[name] = opts[-1][0] if isinstance(opts[-1], tuple) else opts[-1]
        ctx_a = _bind_chosen(ctx, chosen_a)
        ctx_b = _bind_chosen(ctx, chosen_b)
        if _choose_candidates(state, entry, turn, ctx_a) != _choose_candidates(
            state, entry, turn, ctx_b
        ):
            return False
        # Also compare min/max bounds.
        if _choose_bound(entry.get("min"), 1, ctx_a) != _choose_bound(entry.get("min"), 1, ctx_b):
            return False
        if _choose_bound(entry.get("max"), 1, ctx_a) != _choose_bound(entry.get("max"), 1, ctx_b):
            return False
    return True


def _product_with_dependencies(
    chooses: list[Mapping[str, Any]],
    state: GameState,
    turn: int,
    ctx: EvalContext,
) -> list[tuple[Any, ...]]:
    """Backtracking product: at each level, evaluate the entry's candidates
    against the partial selection taken so far, and recurse."""
    results: list[tuple[Any, ...]] = []

    def recurse(level: int, chosen: dict[str, Any], acc: list[Any]) -> None:
        if level == len(chooses):
            results.append(tuple(acc))
            return
        entry = chooses[level]
        ctx_e = _bind_chosen(ctx, chosen)
        cands = _choose_candidates(state, entry, turn, ctx_e)
        lo = _choose_bound(entry.get("min"), 1, ctx_e)
        hi = _choose_bound(entry.get("max"), 1, ctx_e)
        if lo == 1 and hi == 1:
            options: list[Any] = list(cands)
        else:
            options = (
                [tuple(combo) for combo in itertools.combinations(cands, lo)] if lo == hi else []
            )
            if hi > lo:
                for k in range(lo + 1, hi + 1):
                    options.extend(tuple(combo) for combo in itertools.combinations(cands, k))
        name = str(entry.get("as", "value"))
        for opt in options:
            chosen[name] = opt
            recurse(level + 1, chosen, acc + [opt])
            del chosen[name]

    recurse(0, {}, [])
    return results


def _bind_chosen(ctx: EvalContext, chosen: Mapping[str, Any]) -> EvalContext:
    """A context that reads `chosen.<name>` (and bare `<name>` for the
    chosen value) from `chosen`, delegating everything else. A choose entry's
    `where` may also read `picked.<as>` (spite-and-malice's
    fitsC(picked.card, ...)), so an empty `picked` is bound too — an unset
    name reads as None rather than raising, which the `where` treats as
    falsey (the action is simply unavailable for that pick)."""
    base = ctx.lookup

    def lookup(n: str) -> Any:
        if n.startswith("chosen.") and n[len("chosen.") :] in chosen:
            return chosen[n[len("chosen.") :]]
        if n == "chosen":
            return chosen
        if n.startswith("picked."):
            return None  # no pick bound during choose enumeration
        if n == "picked":
            return {}
        return base(n)

    return EvalContext(lookup=lookup, functions=ctx.functions, refresh=ctx.refresh)


def _choose_bound(value: Any, default: int, ctx: EvalContext) -> int:
    """A choose entry's min/max: a literal int, or an expression (which may
    read `chosen.x` — klondike's toColumn max is zone(chosen.from).size())."""
    if value is None:
        return default
    if isinstance(value, int):
        return value
    try:
        return int(value)
    except (TypeError, ValueError):
        return int(_eval(value, ctx))


# ---------------------------------------------------------------- move gen


def _current_step(state: GameState, phase: dict[str, Any]) -> dict[str, Any] | None:
    steps = _params(state, phase).get("steps", [])
    tp = _tp(state)
    idx = int(tp.get("step", 0))
    if idx >= len(steps):
        return None
    step: dict[str, Any] = steps[idx]
    return step


def _action_available(
    state: GameState, action: Mapping[str, Any], turn: int, ctx: EvalContext
) -> bool:
    allowed = action.get("allowed")
    if allowed is not None:
        if not _truthy(_eval(allowed, ctx)):
            return False
    picks = action.get("pick") or []
    chooses = action.get("choose") or []
    if picks or chooses:
        # At least one legal selection must exist. A choose entry's `where`
        # may read `picked.<as>` (spite-and-malice's fitsC(picked.card, ...)),
        # so the picks are enumerated FIRST and the chooses are checked
        # against each pick selection — an action is available when some
        # (pick, choose) pair is legal.
        pick_opts = _enumerate_picks(state, picks, turn, ctx) if picks else [{}]
        if not pick_opts:
            return False
        if chooses:
            for psel in pick_opts:
                ctx_p = _make_sel_lookup_ctx(ctx, psel, {})
                if _enumerate_chooses(state, chooses, turn, ctx_p):
                    return True
            return False
    return True


def legal_turn_moves(state: GameState, phase: dict[str, Any]) -> list[dict[str, Any]]:
    tp = _tp(state)
    turn = int(tp.get("seat", 0))
    state, ctx = _ctx(state)
    step = _current_step(state, phase)
    if step is None:
        return []
    # A step whose `when` is false is skipped (advance to the next step).
    when = step.get("when")
    if when is not None and not _truthy(_eval(when, ctx)):
        return _skip_step(state, phase)
    actions = step.get("actions", [])
    moves: list[dict[str, Any]] = []
    available = [a for a in actions if _action_available(state, a, turn, ctx)]
    if not available:
        return _skip_step(state, phase)
    # An `auto` action that is the only one available is taken without asking.
    if len(available) == 1 and available[0].get("auto"):
        action = available[0]
        return [{"seat": turn, "action": str(action.get("id", "")), "auto": True}]
    for action in available:
        aid = str(action.get("id", ""))
        picks = action.get("pick") or []
        chooses = action.get("choose") or []
        pick_opts = _enumerate_picks(state, picks, turn, ctx) if picks else [{}]
        choose_opts = _enumerate_chooses(state, chooses, turn, ctx) if chooses else [{}]
        for psel in pick_opts:
            for csel in choose_opts:
                # `require` over everything picked and chosen.
                req = action.get("require")
                if req:
                    inner = EvalContext(
                        lookup=_make_sel_lookup(ctx, psel, csel), functions=ctx.functions
                    )
                    if not _truthy(_eval(req, inner)):
                        continue
                moves.append({"seat": turn, "action": aid, "picked": psel, "chosen": csel})
    if not moves:
        return _skip_step(state, phase)
    return moves


def _make_sel_lookup(ctx: EvalContext, picked: Mapping[str, Any], chosen: Mapping[str, Any]) -> Any:
    base = ctx.lookup

    def lookup(n: str) -> Any:
        if n in picked:
            return picked[n]
        if n in chosen:
            return chosen[n]
        return base(n)

    return lookup


def _make_sel_lookup_ctx(
    ctx: EvalContext, picked: Mapping[str, Any], chosen: Mapping[str, Any]
) -> EvalContext:
    """A full EvalContext that reads `picked.<name>` / `chosen.<name>` (and
    the bare `picked` / `chosen` dicts) from the given selections."""
    base = ctx.lookup

    def lookup(n: str) -> Any:
        if n.startswith("picked.") and n[len("picked.") :] in picked:
            return picked[n[len("picked.") :]]
        if n.startswith("chosen.") and n[len("chosen.") :] in chosen:
            return chosen[n[len("chosen.") :]]
        if n == "picked":
            return picked
        if n == "chosen":
            return chosen
        return base(n)

    return EvalContext(lookup=lookup, functions=ctx.functions, refresh=ctx.refresh)


def _skip_step(state: GameState, phase: dict[str, Any]) -> list[dict[str, Any]]:
    """Advance past a step with no available action; if none remain, end the
    turn. Returns a synthetic move that applies the skip."""
    tp = _tp(state)
    steps = _params(state, phase).get("steps", [])
    idx = int(tp.get("step", 0)) + 1
    if idx >= len(steps):
        return [{"seat": int(tp.get("seat", 0)), "action": None, "skipTurn": True}]
    return [{"seat": int(tp.get("seat", 0)), "action": None, "skipTo": idx}]


# ---------------------------------------------------------------- apply


def _bind_picked_chosen(
    ctx: EvalContext, picked: Mapping[str, Any], chosen: Mapping[str, Any]
) -> EvalContext:
    base = ctx.lookup

    def lookup(n: str) -> Any:
        if n.startswith("picked.") and n[len("picked.") :] in picked:
            return picked[n[len("picked.") :]]
        if n.startswith("chosen.") and n[len("chosen.") :] in chosen:
            return chosen[n[len("chosen.") :]]
        if n == "picked":
            return picked
        if n == "chosen":
            return chosen
        return base(n)

    return EvalContext(lookup=lookup, functions=ctx.functions, refresh=ctx.refresh)


def apply_turn_move(state: GameState, move: dict[str, Any], rng: Any) -> GameState:
    from .engine import _current_phase

    phase = _current_phase(state)
    params = _params(state, phase)
    tp = _tp(state)
    turn = int(tp.get("seat", 0))
    state = replace(
        state, log=state.log + ({"event": "turnPlay", "seat": turn, "action": move.get("action")},)
    )

    # A step skip (no available action): move to the next step or end the turn.
    if move.get("skipTo") is not None:
        return _set_tp(state, step=int(move["skipTo"]))
    if move.get("skipTurn"):
        return _end_turn(state, params, rng)

    step = _current_step(state, phase)
    if step is None:
        return _end_turn(state, params, rng)
    actions = step.get("actions", [])
    action = next((a for a in actions if str(a.get("id", "")) == str(move.get("action", ""))), None)
    if action is None:
        return _end_turn(state, params, rng)

    state, ctx = _ctx(state)
    ctx = _bind_picked_chosen(ctx, move.get("picked") or {}, move.get("chosen") or {})
    # Bind `seat` to the player on turn for the effects.
    ctx = EvalContext(
        lookup=_chain(ctx.lookup, "seat", turn), functions=ctx.functions, refresh=ctx.refresh
    )

    # Run the action's effects.
    state = run_effects(state, list(action.get("effects", [])), ctx)
    # Run afterAction (phase-level), after every action.
    after = params.get("afterAction", [])
    if after:
        state, ctx2 = _ctx(state)
        ctx2 = _bind_picked_chosen(ctx2, move.get("picked") or {}, move.get("chosen") or {})
        ctx2 = EvalContext(
            lookup=_chain(ctx2.lookup, "seat", turn), functions=ctx2.functions, refresh=ctx2.refresh
        )
        state = run_effects(state, list(after), ctx2)

    # `then`: what happens next.
    then = action.get("then", "nextStep")
    state = _apply_then(state, phase, params, then, turn, rng)
    return state


def _apply_then(
    state: GameState,
    phase: dict[str, Any],
    params: dict[str, Any],
    then: Any,
    turn: int,
    rng: random.Random,
) -> GameState:
    if isinstance(then, dict) and "if" in then:
        state, ctx = _ctx(state)
        if _truthy(_eval(then["if"], ctx)):
            return _apply_then(state, phase, params, then.get("then", "nextStep"), turn, rng)
        return _apply_then(state, phase, params, then.get("else", "nextStep"), turn, rng)
    kind = str(then or "nextStep")
    if kind == "endPhase":
        return _set_tp(state, done=True)
    if kind == "endTurn":
        return _end_turn(state, params, rng)
    if kind == "extraTurn":
        return _set_tp(state, step=0)
    if kind == "repeatStep":
        return _set_tp(state)
    # nextStep (default)
    steps = params.get("steps", [])
    idx = int(_tp(state).get("step", 0)) + 1
    if idx >= len(steps):
        return _end_turn(state, params, rng)
    return _set_tp(state, step=idx)


def _end_turn(state: GameState, params: dict[str, Any], rng: random.Random) -> GameState:
    """Advance to the next seat (or end the phase if endWhen holds)."""
    tp = _tp(state)
    turn = int(tp.get("seat", 0))
    state, ctx = _ctx(state)
    end_when = params.get("endWhen")
    if end_when is not None:
        try:
            if _truthy(_eval(end_when, ctx)):
                state = run_effects(state, list(params.get("onEnd", [])), ctx)
                return _set_tp(state, done=True)
        except Exception:
            pass
    on_turn_start = params.get("onTurnStart", [])
    nxt = _next_seat(state, params, turn)
    state = _set_tp(state, seat=nxt, step=0)
    if on_turn_start:
        state, ctx = _ctx(state)
        ctx = EvalContext(
            lookup=_chain(ctx.lookup, "seat", nxt), functions=ctx.functions, refresh=ctx.refresh
        )
        state = run_effects(state, list(on_turn_start), ctx)
    return state


def turn_done(state: GameState) -> bool:
    """The phase is done when its turn loop is marked done or no moves remain."""
    tp = _tp(state)
    if tp.get("done"):
        return True
    return False


handler(_MECH)(legal_turn_moves)
applier(_MECH)(apply_turn_move)
