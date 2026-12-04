"""patience.turn: seat-scoped patience (russian bank, spite and malice).

Two seats, each with private stock/tableau/foundation zones, play in
rotation. A turn is one move from the ruleset's move list: the top card
of a zone moves to another of the seat's zones, subject to the move's
``legal`` def (called as def(covering, moving), decision 0005). A
stock-to-tableau draw carries no legality clause in the catalogue
(RB-2.1/SM-2.1), so it is always available while the stock lasts.

The ``stop`` action (russian bank RB-3.1) sets the ruleset's ``stop.set``
variable for the acting seat through the effect language, with the seat
bound to the address's binder name (``s`` or ``seat``). A stopped seat
passes on its turns. When every seat passes in a row nobody can move:
the phase ends and the engine ranks the seats by the ruleset's end
``rank`` (descending(foundation), then descending(tableau) for russian
bank). A seat reaching the end condition (spite and malice: all 52 cards
on the foundation) finishes the game directly through the continuous
end check.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .context import build_ctx
from .engine import applier, handler
from .solitaire import _call_def, _rank
from .state import GameState


def on_phase_enter(state: GameState) -> GameState:
    """Start the rotation at seat 0 (catalogue firstPlayer is always
    "first" for the patience rulesets)."""
    return replace(state, mech={**state.mech, "pat_turn": 0, "pat_passes": 0})


def _foundation_first_is_ace(card: str) -> bool:
    return _rank(card) == "A"


def legal_patience_moves(state: GameState, phase: dict[str, Any]) -> list[dict[str, Any]]:
    """Every legal move for the seat whose turn it is."""
    params = phase.get("params", {})
    seat = int(state.mech.get("pat_turn", 0))
    moves: list[dict[str, Any]] = []

    for m in params.get("moves", []):
        src = str(m.get("from"))
        dst = str(m.get("to"))
        src_zone = state.zones.get(src, seat)
        if not src_zone.cards:
            continue
        card = src_zone.cards[-1]  # single stacks: the top card is the move
        dst_zone = state.zones.get(dst, seat)
        top = dst_zone.cards[-1] if dst_zone.cards else None
        if top is None:
            # An empty pile constrains nothing except the ace-start rule:
            # both catalogue patience games build their foundation from
            # the ace (RB-2.3 / SM-2.3); a tableau accepts any lead card.
            if dst == "foundation" and _rank(card) != "A":
                continue
        elif "legal" in m:
            # Def argument order follows each def's own convention:
            # canStack(covering, moving) but canFound(moving, covering) —
            # the catalogue writes "one higher than the card already
            # there" for foundations, so there a is the placed card.
            pair = (card, top) if dst == "foundation" else (top, card)
            if not _call_def(state, str(m["legal"]), *pair):
                continue
        moves.append({"seat": seat, "from": src, "card": card, "to": dst})

    if params.get("stop"):
        moves.append({"seat": seat, "call": "stop"})
    if not moves:
        moves.append({"seat": seat, "call": "pass"})
    return moves


def apply_patience_move(state: GameState, move: dict[str, Any], rng: Any) -> GameState:
    del rng  # patience moves are deterministic
    from .engine import _check_end, _current_phase

    phase = _current_phase(state)
    params = phase.get("params", {})
    seat = int(move.get("seat", state.mech.get("pat_turn", 0)))
    zones = state.zones
    log: tuple[dict[str, Any], ...] = ()
    passes = 0

    if move.get("call") == "pass":
        log = ({"event": "pass", "seat": seat},)
        passes = int(state.mech.get("pat_passes", 0)) + 1
    elif move.get("call") == "stop":
        from .effects import run_effects
        from .expr import EvalContext
        from .trick import _load_defs

        stop = params.get("stop", {})
        _, ctx = build_ctx(state)
        _load_defs(state, ctx)
        outer = ctx.lookup

        def lookup(n: str) -> Any:
            # stop.set may address the seat as deal.stopped[s] or
            # deal.stopped[seat]; bind both spellings.
            if n in ("s", "seat"):
                return seat
            return outer(n)

        effects = [{"set": stop.get("set", "deal.stopped[s]"), "to": stop.get("to", "true")}]
        state = run_effects(state, effects, EvalContext(lookup=lookup, functions=ctx.functions))
        log = ({"event": "stop", "seat": seat},)
    else:
        src = str(move["from"])
        dst = str(move["to"])
        card = str(move["card"])
        src_owner = seat if state.zones.scopes.get(src) == "seat" else None
        dst_owner = seat if state.zones.scopes.get(dst) == "seat" else None
        src_zone = zones.get(src, src_owner)
        zones = zones.put(src, src_owner, src_zone.remove_all((card,)))
        zones = zones.put(dst, dst_owner, zones.get(dst, dst_owner).add(card, True))
        log = ({"event": "move", "seat": seat, "cards": [card], "to": dst},)

    nxt = (seat + 1) % state.num_seats
    state = replace(
        state,
        zones=zones,
        log=state.log + log,
        mech={**state.mech, "pat_turn": nxt, "pat_passes": passes},
    )
    return _check_end(state, after_deal=False)


def pat_done(state: GameState) -> bool:
    """The phase ends at the ruleset's end condition (checked after every
    move) or once every seat passed in a row: nobody can move."""
    return int(state.mech.get("pat_passes", 0)) >= state.num_seats


handler("patience.turn")(legal_patience_moves)
applier("patience.turn")(apply_patience_move)
