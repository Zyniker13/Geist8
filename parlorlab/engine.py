"""The phase engine: step through phases, expose legal moves, apply moves."""

from __future__ import annotations

import random
from collections.abc import Mapping
from dataclasses import replace
from typing import Any

from .context import advance_rng, build_ctx
from .deal import apply_deal, first_dealer
from .effects import run_effects
from .expr import EvalContext, evaluate_source
from .state import GameState


class RulesError(Exception):
    """The interpreter cannot run this ruleset yet."""


class MoveError(Exception):
    """The move is not legal in this state."""


def new_game(
    doc: dict[str, Any],
    seed: int,
    num_players: int | None = None,
    overrides: dict[str, Any] | None = None,
) -> GameState:
    """Deal the first cycle and park the engine at the first non-deal phase."""
    from .load import new_state

    if doc.get("format") == "parlor.session/1":
        from .session import new_session_game

        return new_session_game(doc, seed, num_players=num_players, overrides=overrides)
    state = new_state(doc, num_players=num_players, overrides=overrides)
    rng = random.Random(seed)
    state = advance_rng(state, rng)
    return _start_deal_cycle(state, rng)


def _start_deal_cycle(state: GameState, rng: random.Random) -> GameState:
    doc = state.ruleset
    while True:
        state, dealer = first_dealer(doc, state, rng)
        state = advance_rng(state, rng)
        # Reset the deal-lifetime vars BEFORE the deal runs, so the deal's own
        # `then` effects (the audited catalogue sets deal.suit from the turned
        # card) write into a clean slate and are not wiped afterwards.
        state = _reset_deal_vars(state, doc)
        state = apply_deal(state, rng)
        state = replace(
            state,
            mech={k: v for k, v in state.mech.items() if k in ("moves", "lastDealt")},
        )
        state = replace(
            state,
            dealer=dealer,
            deal_index=state.deal_index,
            phase_index=0,
            trick=(),
            trick_number=0,
        )
        # Skip the deal phase itself; it already ran.
        state = _enter_first_action_phase(state)
        state = _on_phase_enter(state)
        # The audited catalogue's solitaire/stops games use end.when "true"
        # with check afterDeal: the match ends AFTER the deal cycle's phases
        # complete (the turn-play loop runs to its endWhen, onEnd writes the
        # result, then the cycle ends). Checking end here — before any move —
        # would finish the game at new_game. Only check end at the cycle start
        # when the ruleset actually declares a condition that can hold before
        # the first move (a real `when`, not the literal "true").
        when = state.ruleset.get("end", {}).get("when", "false")
        check = state.ruleset.get("end", {}).get("check", "afterDeal")
        if not (str(when) == "true" and check == "afterDeal"):
            state = _check_end(state, after_deal=True)
        if state.finished:
            return state
        # A deal that starts with no legal move (a solitaire.turn phase
        # already done, e.g. a Gaps deal with no fillable gap) must still
        # complete its cycle. Loop instead of recursing through _after_cycle
        # so a run of no-move deals cannot blow the stack. Only solitaire.turn
        # styles are gated here: solitaire.golf and patience.turn have their
        # own done checks in _advance and must not be forced through sol_done.
        phase = _current_phase(state)
        if phase.get("mechanic") == "solitaire.turn":
            from .solitaire import sol_done

            if sol_done(state):
                state = _run_score_phase(state, rng)
                state = _check_end(state, after_deal=True)
                if state.finished:
                    return state
                state = replace(state, deal_index=state.deal_index + 1)
                continue
        return state


def _reset_deal_vars(state: GameState, doc: Mapping[str, Any]) -> GameState:
    """Reset every deal-lifetime variable to its declared initial value.

    The scope names say a deal's lifetime: `deal`, `seatDeal` and `teamDeal`
    end when the deal cycle does. Without this, an auction-level redeal
    (Schafkopf's all-pass, proposal 0004) leaks the previous deal's contract
    into the next auction and every later deal all-passes. Match-lifetime
    scopes (match, teamMatch, seatMatch) are untouched, and a ruleset that
    rewrites its deal vars each deal (the catalogue's pattern) is unaffected.
    """
    from .load import _initial_value

    deal_scopes = {"deal": "deal", "seatDeal": "seat", "teamDeal": "team"}
    fresh: dict[str, dict[str, dict[Any, Any]]] = {}
    for name, spec in doc.get("vars", {}).items():
        scope = deal_scopes.get(str(spec.get("scope", "")))
        if scope is None:
            continue
        initial = _initial_value(spec.get("initial", "0"))
        storage = state.vars.get(scope)
        if storage is None or name not in storage:
            continue
        keys = (
            range(state.num_seats)
            if scope == "seat"
            else range(state.num_teams)
            if scope == "team"
            else [0]
        )
        fresh.setdefault(scope, {})[name] = {k: initial for k in keys}
    if not fresh:
        return state
    vars_ = {**state.vars}
    for scope, names in fresh.items():
        vars_[scope] = {**vars_[scope], **names}
    return replace(state, vars=vars_)


def _phases(state: GameState) -> list[dict[str, Any]]:
    return list(state.ruleset["phases"])


def _on_phase_enter(state: GameState) -> GameState:
    """Let a mechanic initialize when its phase becomes current."""
    mech = _current_phase(state).get("mechanic")
    if mech == "count-play":
        from .countplay import on_phase_enter

        entered: GameState = on_phase_enter(state)
        return entered
    if mech == "pile.adding":
        from .adding import on_phase_enter as adding_enter

        entered_add: GameState = adding_enter(state)
        return entered_add
    if mech == "shedding.turn":
        from .shedding import on_phase_enter as shed_enter

        entered_shed: GameState = shed_enter(state)
        return entered_shed
    if mech == "beating.turn":
        from .beating import _on_phase_enter as beating_enter

        entered_beat: GameState = beating_enter(state)
        return entered_beat
    if mech == "melding.turn":
        from .melding import on_phase_enter as melding_enter

        entered_meld: GameState = melding_enter(state)
        return entered_meld
    if mech == "climbing.round":
        from .climbing import on_phase_enter as climb_enter

        entered_climb: GameState = climb_enter(state)
        return entered_climb
    if mech == "passing.turn":
        from .oldmaid import on_phase_enter as om_enter

        entered_om: GameState = om_enter(state)
        return entered_om
    if mech == "fishing.turn":
        from .fishing import on_phase_enter as fish_enter

        entered_fish: GameState = fish_enter(state)
        return entered_fish
    if mech == "fishing.capture":
        from .capture import on_phase_enter as cap_enter

        entered_cap: GameState = cap_enter(state)
        return entered_cap
    if mech == "war.round":
        from .war import war_enter

        entered_war: GameState = war_enter(state)
        return entered_war
    if mech == "beggar.turn":
        from .war import beg_enter

        entered_beg: GameState = beg_enter(state)
        return entered_beg
    if mech == "memory.turn":
        from .memory import mem_enter

        entered_mem: GameState = mem_enter(state)
        return entered_mem
    if mech == "layout.turn":
        from .layout import layout_enter

        entered_layout: GameState = layout_enter(state)
        return entered_layout
    if mech == "stops.play":
        from .stops import stops_enter

        entered_stops: GameState = stops_enter(state)
        return entered_stops
    if mech == "turn-play":
        from .turnplay import on_phase_enter as turn_enter

        entered_turn: GameState = turn_enter(state)
        return entered_turn
    if mech == "draw.turn":
        from .draw import draw_enter

        entered_draw: GameState = draw_enter(state)
        return entered_draw
    if mech in ("solitaire.turn", "patience.turn"):
        if mech == "patience.turn":
            from .patience import on_phase_enter as patience_enter

            entered_pat: GameState = patience_enter(state)
            return entered_pat
        from .solitaire import on_phase_enter as solitaire_enter

        entered_sol: GameState = solitaire_enter(state)
        return entered_sol
    if mech == "solitaire.golf":
        from .solitaire import on_phase_enter as solitaire_enter

        entered_golf: GameState = solitaire_enter(state)
        return entered_golf
    # A phase's own `before` effects (documented effect site: DSL survey
    # "phase before/after"; the checker validates them). Runs once when the
    # phase becomes current — e.g. team assignment after the auction named
    # the declarer (proposal 0005's assigned teams + 0004's post-bid choice).
    before = _current_phase(state).get("before")
    if isinstance(before, list) and before:
        state, ctx = build_ctx(state)
        _load_defs(state, ctx)
        state = run_effects(state, before, ctx)
    return state


def _register_mechanics() -> None:
    """Import every mechanic module once so its handlers register.

    Mechanic modules register at import time; the enter path pulls war and
    memory in, but a ruleset that lands straight on a later mechanic (golf
    lands on draw.turn) would otherwise hit legal_moves() before its module
    has ever been imported. A function-level import runs after this module
    is fully initialized, so the circular import is harmless.
    """
    import importlib

    for name in (
        "adding",
        "auction",
        "beating",
        "capture",
        "climbing",
        "countplay",
        "discards",
        "draw",
        "fishing",
        "kitty",
        "layout",
        "meld",
        "melding",
        "memory",
        "oldmaid",
        "passing",
        "premium",
        "proposal",
        "purge",
        "show",
        "solitaire",
        "patience",
        "starter",
        "stops",
        "trick",
        "war",
    ):
        importlib.import_module(f".{name}", __package__)


def _enter_first_action_phase(state: GameState) -> GameState:
    """After a deal, land on the first phase a player can act in."""
    phases = _phases(state)
    idx = state.phase_index
    while idx < len(phases) and phases[idx].get("mechanic") in ("deal",):
        idx += 1
    # A hold deal (passOffset 0) has no passing; skip the pass phase.
    if idx < len(phases) and phases[idx].get("mechanic") == "exchange.pass":
        from .passing import _pass_offset

        if _pass_offset(state, phases[idx].get("params", {})) == 0:
            idx += 1
    return _skip_unsatisfied(replace(state, phase_index=idx))


def _phase_satisfied(state: GameState, phase: dict[str, Any]) -> bool:
    """Whether a phase should actually run: its `when` holds and `skipIf`
    doesn't (ruleset-level gating, e.g. euchre's pickup only when the upcard
    survived the auction, hearts' pass only when passOffset != 0)."""
    skip = phase.get("params", {}).get("skipIf")
    if skip is not None:
        try:
            state, ctx = build_ctx(state)
            _load_defs(state, ctx)
            if bool(evaluate_source(str(skip), ctx)):
                return False
        except Exception:
            pass
    when = phase.get("when")
    if when is None or isinstance(when, bool):
        return when is not False
    try:
        state, ctx = build_ctx(state)
        _load_defs(state, ctx)
        return bool(evaluate_source(str(when), ctx))
    except Exception:
        return True  # a malformed `when` must not swallow the phase


def _skip_unsatisfied(state: GameState) -> GameState:
    """Advance past phases whose gating is not satisfied."""
    phases = _phases(state)
    idx = state.phase_index
    while idx < len(phases) and not _phase_satisfied(state, phases[idx]):
        idx += 1
    if idx != state.phase_index:
        state = replace(state, phase_index=idx)
    return state


def _current_phase(state: GameState) -> dict[str, Any]:
    phases = _phases(state)
    if state.phase_index >= len(phases):
        return {}
    return phases[state.phase_index]


def is_finished(state: GameState) -> bool:
    return state.finished


def legal_moves(state: GameState) -> list[dict[str, Any]]:
    """The moves any seat may make in the current phase (seat included)."""
    _register_mechanics()
    if state.finished:
        return []
    from .session import is_session, legal_session_moves

    if is_session(state):
        return legal_session_moves(state)
    phase = _current_phase(state)
    mech = phase.get("mechanic") or ""
    if mech == "score":
        return [{}]  # score phases run automatically; one no-choice move
    handler_fn = _HANDLERS.get(mech)
    if handler_fn is None:
        raise RulesError(f"mechanic {mech!r} not implemented yet")
    moves: list[dict[str, Any]] = handler_fn(state, phase)
    return moves


def apply(state: GameState, move: dict[str, Any], rng: random.Random | None = None) -> GameState:
    _register_mechanics()
    """Apply a legal move, returning the new state. Pure: no mutation."""
    if state.finished:
        raise MoveError("game is finished")
    from .session import apply_session, is_session

    if is_session(state):
        return apply_session(state, move, rng)
    if move not in legal_moves(state):
        raise MoveError(f"move not legal: {move!r}")
    rng = rng or _rng_from(state)
    mech = _current_phase(state).get("mechanic") or ""
    if mech == "score":
        state = _run_score_phase(state, rng)
        return _after_cycle(state, rng)
    handler = _APPLIERS[mech]
    state = handler(state, move, rng)
    if mech == "climbing.round":
        from .climbing import advance as climb_advance

        state = climb_advance(state, rng)
    state = _record_score_order(state)
    return _advance(state, rng)


def _record_score_order(state: GameState) -> GameState:
    """scoreOrder (Piquet 0013, M19): when the ruleset declares `scoreOrder`,
    record the tick (the move counter) at which each seat's declaration and
    play score first crossed zero this deal. The record is the event-ordering
    primitive the repique/pique read: "reached 30 before the opponent scored"
    becomes a comparison of recorded ticks, not a current-state snapshot.

    The score vars are the deal-scoped seat vars named in the ruleset's
    `scoreOrder` block: {"decl": <var>, "play": <var>}, each a seatDeal int.
    """
    spec = state.ruleset.get("scoreOrder")
    if not isinstance(spec, dict):
        return state
    order = {int(s): dict(v) for s, v in state.mech.get("score_order", {}).items()}
    tick = int(state.mech.get("moves", 0)) + 1
    changed = False
    for kind, var in spec.items():
        name = str(var)
        scope = state.var_scope.get(name)
        if scope != "seat":
            continue
        table = state.vars.get("seat", {}).get(name, {})
        for seat, value in table.items():
            seat = int(seat)
            if value is not None and int(value) > 0 and order.get(seat, {}).get(kind) is None:
                order.setdefault(seat, {})[kind] = tick
                changed = True
    if not changed:
        return state
    from dataclasses import replace as _rep

    return _rep(state, mech={**state.mech, "score_order": order, "moves": tick})


def _rng_from(state: GameState) -> random.Random:
    """The seeded RNG carried in the state, so replays reproduce exactly."""
    from .context import shuffle_rng

    return shuffle_rng(state)


def _advance(state: GameState, rng: random.Random) -> GameState:
    """Move the engine forward: next phase / next deal / end check."""
    state = advance_rng(state, rng)
    state = _skip_unsatisfied(state)
    phase = _current_phase(state)
    # Multi-seat phases are simultaneous: stay in the phase until every seat
    # has acted (exchange.pass tracks that in mech["passed"]).
    if phase.get("mechanic") == "exchange.pass":
        from .passing import pass_complete

        if not pass_complete(state):
            return state
    if phase.get("mechanic") == "exchange.discardTo":
        from .discards import discard_complete

        if not discard_complete(state):
            return state
    if phase.get("mechanic") == "exchange.proposal":
        from .proposal import proposal_done

        if not proposal_done(state):
            return state
    if phase.get("mechanic") == "exchange.purge":
        from .purge import purge_done

        if not purge_done(state):
            return state
    if phase.get("mechanic") == "auction.premium":
        from .premium import premium_done

        if not premium_done(state):
            return state
    if phase.get("mechanic") == "count-play":
        from .countplay import count_play_done

        if not count_play_done(state):
            return state
    if phase.get("mechanic") == "pile.adding":
        from .adding import adding_done

        if not adding_done(state):
            return state
    if phase.get("mechanic") == "show":
        order = phase.get("params", {}).get("order", [])
        if int(state.mech.get("shown", 0)) < len(order):
            return state
    if phase.get("mechanic") in ("auction.rounds", "auction.ladder"):
        from .auction import auction_done
        from .ladder import ladder_done, ladder_redeal

        if phase.get("mechanic") == "auction.ladder":
            if ladder_redeal(state) or state.mech.get("ladder_void"):
                return _start_deal_cycle(state, rng)
            if not ladder_done(state):
                return state
        elif state.mech.get("auction_redeal"):
            return _start_deal_cycle(state, rng)
        elif not auction_done(state):
            return state
    if phase.get("mechanic") == "trick-play":
        params = phase.get("params", {})
        if params.get("tricks") == "untilHandsEmpty":
            from .trick import _active_seats

            active = _active_seats(state, params)
            if any(len(state.zones.cards_of("hand", s)) > 0 for s in active):
                return state  # tricks remain
        elif isinstance(params.get("tricks"), int):
            if state.trick_number < params["tricks"]:
                return state  # fixed number of tricks remains
    if phase.get("mechanic") == "shedding.turn":
        from .shedding import shed_done

        if not shed_done(state):
            return state  # the shed loop continues
    if phase.get("mechanic") == "beating.turn":
        from .beating import beating_done

        if not beating_done(state):
            return state  # the attack/defend loop continues
    if phase.get("mechanic") == "melding.turn":
        from .melding import meld_done

        if not meld_done(state):
            return state  # the meld loop continues
    if phase.get("mechanic") == "climbing.round":
        from .climbing import climb_done

        if not climb_done(state):
            return state  # the climbing loop continues
    if phase.get("mechanic") == "passing.turn":
        from .oldmaid import oldmaid_done

        if not oldmaid_done(state):
            return state  # the old-maid loop continues
    if phase.get("mechanic") == "fishing.turn":
        from .fishing import fishing_done

        if not fishing_done(state):
            return state  # the fishing loop continues
    if phase.get("mechanic") == "fishing.capture":
        from .capture import capture_done, finish_deal

        if capture_done(state):
            state = finish_deal(state)  # leftover collection, then fall through
        else:
            return state  # the capture loop continues
    if phase.get("mechanic") in ("war.round", "beggar.turn"):
        from .war import beg_done, beg_pass_back, war_done, war_pass_back, war_resolve

        if phase.get("mechanic") == "war.round":
            state = war_resolve(state)
            if state.mech.get("war_pile"):
                # A pending war payment or unresolved tie: keep looping.
                return war_pass_back(state)
            if not war_done(state):
                return war_pass_back(state)
        else:
            if not beg_done(state):
                return beg_pass_back(state)
        # done: fall through to the next phase
    if phase.get("mechanic") == "memory.turn":
        from .memory import mem_done

        if not mem_done(state):
            return state  # the memory loop continues
    if phase.get("mechanic") == "layout.turn":
        from .layout import layout_done

        if not layout_done(state):
            return state  # play/pass moves advance the turn themselves
    if phase.get("mechanic") == "stops.play":
        from .stops import stops_done

        if not stops_done(state):
            return state  # the matching loop continues
    if phase.get("mechanic") == "turn-play":
        from .turnplay import turn_done

        if not turn_done(state):
            return state  # the turn loop continues
    if phase.get("mechanic") == "draw.turn":
        from .draw import draw_done

        if not draw_done(state):
            return state  # the deal runs until a knock
    if phase.get("mechanic") == "solitaire.turn":
        from .solitaire import sol_done

        if not sol_done(state):
            return state  # patience: runs until the end condition finishes it
    if phase.get("mechanic") == "solitaire.golf":
        from .solitaire import golf_done

        if not golf_done(state):
            return state  # golf: runs until the stock is out and nothing plays
    if phase.get("mechanic") == "patience.turn":
        from .patience import pat_done

        if not pat_done(state):
            return state  # seat-scoped patience: runs until both stop / win
    # Trick-play and turn loops advance internally; when their handler returns,
    # the phase is complete. Move to the next phase.
    phases = _phases(state)
    idx = state.phase_index + 1
    state = _skip_unsatisfied(replace(state, phase_index=idx))
    idx = state.phase_index
    if idx >= len(phases):
        return _after_cycle(state, rng)
    state = _on_phase_enter(state)
    return _check_end(state, after_deal=False)


def _after_cycle(state: GameState, rng: random.Random) -> GameState:
    """All phases done for this deal cycle: score, end-check, maybe redeal."""
    state = _run_score_phase(state, rng)  # no-op if none pending
    state = _check_end(state, after_deal=True)
    if state.finished:
        return state
    state = replace(state, deal_index=state.deal_index + 1)
    return _start_deal_cycle(state, rng)


def _run_score_phase(state: GameState, rng: random.Random) -> GameState:
    """Find the score phase in the cycle and run its effects exactly once."""
    for phase in _phases(state):
        if phase.get("mechanic") != "score":
            continue
        if state.mech.get("scored_deal") == state.deal_index:
            return state
        params = phase.get("params", {})
        effects = list(params.get("effects", []))
        state, ctx = build_ctx(state)
        _load_defs(state, ctx)
        state = run_effects(state, effects, ctx)
        state = replace(state, mech={**state.mech, "scored_deal": state.deal_index})
        state = replace(state, log=state.log + ({"event": "score", "deal": state.deal_index},))
    return state


def _load_defs(state: GameState, ctx: EvalContext) -> None:
    from .trick import _load_defs as _load

    _load(state, ctx)


def _check_end(state: GameState, after_deal: bool) -> GameState:
    end = state.ruleset.get("end", {})
    check = end.get("check", "afterDeal")
    if check == "continuous" and not after_deal:
        # Solitaire: check after every move.
        pass
    elif check != "afterDeal" and not after_deal:
        return state
    if check == "continuous" and not _end_when(state):
        return state
    if check == "continuous" and not after_deal:
        # The end condition holds mid-cycle, but the deal's score phase
        # (if any, and not yet run for this deal) must still execute so
        # the final score is recorded before the game is finished.
        pending = any(p.get("mechanic") == "score" for p in _phases(state)[state.phase_index :])
        if pending and state.mech.get("scored_deal") != state.deal_index:
            return state
    if check == "afterDeal":
        # afterDeal checks run after each full deal cycle (post-score).
        if not _just_scored(state) and not after_deal:
            return state
    if _end_when(state):
        return _finish(state, end)
    return state


def _just_scored(state: GameState) -> bool:
    return bool(state.mech.get("scored", False))


def _end_when(state: GameState) -> bool:
    end = state.ruleset.get("end", {})
    when = end.get("when", "false")
    state, ctx = build_ctx(state)
    from .trick import _load_defs

    _load_defs(state, ctx)
    if isinstance(when, bool):
        return when
    if str(when) == "dealDone":
        # Catalogue keyword: the game ends when its deals are exhausted
        # (e.g. briscola plays the whole 40-card deck down).
        stock = state.zones.cards_of("stock")
        return not stock
    try:
        result: bool = bool(evaluate_source(str(when), ctx))
        return result
    except Exception:
        return False


def _finish(state: GameState, end: dict[str, Any]) -> GameState:
    state, ctx = build_ctx(state)
    from .trick import _load_defs

    _load_defs(state, ctx)
    rank = end.get("rank", "")
    ranking = _ranking(state, rank, ctx)
    state = run_effects(state, list(end.get("matchEffects", [])), ctx)
    log = {"event": "end", "ranking": ranking}
    return replace(state, finished=True, log=state.log + (log,))


def _ranking(state: GameState, rank: str, ctx: EvalContext) -> list[Any]:
    if not rank:
        return []
    # rank is a comma-separated list of criteria, e.g.
    # "ascending(match.score)" or "descending(foundation), descending(tableau)":
    # earlier criteria take precedence over later ones.
    import re

    parts = [p.strip() for p in rank.split(",") if p.strip()]
    orders: list[list[int]] = []
    for part in parts:
        m = re.fullmatch(r"(a|de)scending\((.+)\)", part)
        if not m:
            continue
        values = _rank_values(state, m.group(2), ctx)
        order = sorted(range(state.num_seats), key=lambda s: values[s])
        if m.group(1) == "de":
            order.reverse()
        orders.append(order)
    if not orders:
        return []
    order = orders[0]
    for later in orders[1:]:
        # Stable-tie: seats tied so far keep their relative order from the
        # next criterion (ordering by (index in this criterion, seat) while
        # partitioning by the previous order).
        buckets = {s: i for i, s in enumerate(order)}
        order = sorted(
            order,
            key=lambda s: (buckets[s], later.index(s)),
        )
    return [{"seat": s, "value": _rank_value_of(state, rank, s, ctx)} for s in order]


def _rank_value_of(state: GameState, rank: str, seat: int, ctx: EvalContext) -> Any:
    """The primary criterion's value for the seat, for the log entry."""
    import re

    first = rank.split(",")[0].strip()
    m = re.fullmatch(r"(a|de)scending\((.+)\)", first)
    if not m:
        return 0
    values = _rank_values(state, m.group(2), ctx)
    return values[seat]


def _rank_values(state: GameState, expr: str, ctx: EvalContext) -> list[int]:
    import re

    # Supported shapes: match.score (seat vars), match.score[t] handled per team,
    # handCount, moves, and a bare zone name (per-seat card count of that zone,
    # e.g. russian-bank's "descending(foundation), descending(tableau)").
    m = re.match(r"(?:match|deal|seat)\.([A-Za-z_]\w*)$", expr)
    if m:
        name = m.group(1)
        table = state.vars["seat"].get(name) or state.vars["team"].get(name) or {}
        return [int(table.get(s, 0)) for s in range(state.num_seats)]
    if expr == "handCount":
        return [len(state.zones.cards_of("hand", s)) for s in range(state.num_seats)]
    if expr == "moves":
        return [int(state.mech.get("moves", 0))] * state.num_seats
    if re.fullmatch(r"[A-Za-z_]\w*", expr) and expr in state.zones.ids:
        return [
            len(state.zones.get(expr, s).cards)
            if state.zones.scopes.get(expr) == "seat"
            else len(state.zones.get(expr).cards)
            for s in range(state.num_seats)
        ]
    return [0] * state.num_seats


_HANDLERS: dict[str, Any] = {}
_APPLIERS: dict[str, Any] = {}


def handler(mech: str) -> Any:
    def wrap(fn: Any) -> Any:
        _HANDLERS[mech] = fn
        return fn

    return wrap


def legal(mech: str) -> Any:
    """Register the legal-move generator for a mechanic (optional override)."""

    def wrap(fn: Any) -> Any:
        _HANDLERS[mech] = fn
        return fn

    return wrap


def applier(mech: str) -> Any:
    def wrap(fn: Any) -> Any:
        _APPLIERS[mech] = fn
        return fn

    return wrap


def current_ctx(state: GameState) -> EvalContext:
    _, ctx = build_ctx(state)
    return ctx


# Mechanics register themselves into _HANDLERS/_APPLIERS on first import of a
# mechanical module. Imported here to avoid a circular import at module load.
from . import (  # noqa: E402,F401  (registers mechanics)
    auction,
    capture,
    climbing,
    countplay,
    discards,
    fishing,
    kitty,
    ladder,
    melding,
    memory,
    oldmaid,
    passing,
    show,
    solitaire,
    starter,
    trick,
    turnplay,
    war,
)
from . import meld as _meld  # noqa: E402,F401  (registers meld.declare)
