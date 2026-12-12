"""The multi-game session wrapper (proposal 0037 / decision 0054).

A `parlor.session/1` document composes N distinct rulesets played back to
back — each child is an ordinary single-game ruleset with its own setup,
phases, and end — and resolves the overall winner from the combined result
of all the parts. This is the structural primitive Michigan / Tripoli (0037)
is blocked on: its catalogue-defining feature is the three-part session, and
a single ruleset describes ONE game.

The session is a distinct GameState shape (`session=True`, with `session_index`
and `session_parts`): the engine's `legal_moves`/`apply` dispatch on it, and
the phase engine never touches it. Each part runs to its own end; when a part
finishes, its seat scores are read (the first seat-scoped var the part
declares — the catalogue's score pattern), summed into the running total, and
the next part starts. When the last part finishes, the combine expression
resolves the overall winner.
"""

from __future__ import annotations

import random
from collections.abc import Mapping
from dataclasses import replace
from typing import Any

from .state import GameState


class SessionError(Exception):
    """The session document is malformed or a part cannot run."""


def is_session(state: GameState) -> bool:
    return bool(state.mech.get("session"))


def session_part_index(state: GameState) -> int:
    return int(state.mech.get("session_index", 0))


def session_part(state: GameState) -> Mapping[str, Any]:
    parts = state.mech.get("session_parts") or []
    part: Mapping[str, Any] = parts[session_part_index(state)]
    return part


def new_session_game(
    doc: Mapping[str, Any],
    seed: int,
    num_players: int | None = None,
    overrides: dict[str, Any] | None = None,
) -> GameState:
    """Build the initial GameState for a session: a holder whose current part
    is the first part, dealt and parked at its first action phase."""
    from .engine import new_game
    from .state import GameState

    parts = doc.get("parts") or []
    if not parts:
        raise SessionError("a session needs at least one part")
    n = (
        num_players
        if num_players is not None
        else int(parts[0].get("players", {}).get("default", 4))
    )
    for i, part in enumerate(parts):
        counts = [int(c) for c in part.get("players", {}).get("counts", [])]
        if counts and n not in counts:
            raise SessionError(f"part {i} does not support {n} players; counts={counts}")
    inner = new_game(dict(parts[0]), seed, num_players=n, overrides=overrides)
    return GameState(
        ruleset_id=str(doc.get("id", "?")),
        num_seats=n,
        num_teams=inner.num_teams,
        zones=inner.zones,
        vars=inner.vars,
        rng_state=inner.rng_state,
        var_type=inner.var_type,
        dealer=inner.dealer,
        deal_index=0,
        phase_index=0,
        ruleset=dict(doc),
        var_scope=inner.var_scope,
        mech={
            "session": True,
            "session_index": 0,
            "session_parts": list(parts),
            "session_total": {},
            "session_state": inner,
        },
    )


def _part_scores(state: GameState, part: Mapping[str, Any]) -> dict[int, Any]:
    """Read the part's finished seat scores: the first seat-scoped var it
    declares (the catalogue's score pattern). Returns {seat: value}."""
    for name, spec in (part.get("vars") or {}).items():
        if spec.get("scope") in ("seatMatch", "seatDeal"):
            table = state.vars.get("seat", {}).get(name, {})
            if table:
                return {int(k): v for k, v in table.items()}
    return {}


def _accumulate(state: GameState, part_scores: Mapping[int, Any]) -> GameState:
    """Add a finished part's seat scores into the running total."""
    total = dict(state.mech.get("session_total") or {})
    for seat, value in part_scores.items():
        if isinstance(value, (int, float)):
            total[seat] = total.get(seat, 0) + value
    return replace(state, mech={**state.mech, "session_total": total})


def legal_session_moves(state: GameState) -> list[dict[str, Any]]:
    """The legal moves of the current part, tagged with the part index."""
    from .engine import legal_moves

    return legal_moves(_part_state(state))


def _part_state(state: GameState) -> GameState:
    """The underlying GameState of the current part (the session state carries
    the part's state in mech["session_state"])."""
    inner: GameState | None = state.mech.get("session_state")
    if inner is None:
        raise SessionError("session state has no current part")
    return inner


def apply_session(
    state: GameState, move: dict[str, Any], rng: random.Random | None = None
) -> GameState:
    """Apply a move to the current part; advance to the next part when it ends."""
    from .engine import apply, is_finished

    inner = _part_state(state)
    if is_finished(inner):
        raise SessionError("the current part is already finished")
    inner = apply(inner, move, rng)
    state = replace(state, mech={**state.mech, "session_state": inner})
    if is_finished(inner):
        rng = rng or _rng_from_session(state)
        state = _advance_session(state, rng)
    return state


def _rng_from_session(state: GameState) -> random.Random:
    rng = random.Random()
    rng.setstate(tuple(state.rng_state))
    return rng


def _advance_session(state: GameState, rng: random.Random) -> GameState:
    """The current part finished: bank its scores and start the next part, or
    finish the session after the last one."""
    inner = _part_state(state)
    parts = state.mech.get("session_parts") or []
    idx = session_part_index(state)
    state = _accumulate(state, _part_scores(inner, parts[idx]))
    if idx + 1 >= len(parts):
        return _finish_session(state)
    from .engine import new_game

    nxt = new_game(dict(parts[idx + 1]), rng.getrandbits(48), num_players=state.num_seats)
    return replace(
        state,
        mech={**state.mech, "session_index": idx + 1, "session_state": nxt},
    )


def _finish_session(state: GameState) -> GameState:
    """All parts done: resolve the overall winner from the combine rank."""
    total = state.mech.get("session_total") or {}
    combine = state.ruleset.get("combine", {})
    rank = str(combine.get("rank", ""))
    ranking = _rank_seats(total, rank)
    log = {"event": "session-end", "ranking": ranking, "total": dict(total)}
    return replace(
        state,
        finished=True,
        mech={**state.mech, "session_ranking": ranking},
        log=state.log + (log,),
    )


def _rank_seats(total: Mapping[int, Any], rank: str) -> list[int]:
    """Order the seats by the combine rank expression over the running total.
    A rank of "descending(total)" orders by the accumulated score, high to
    low; an empty rank leaves insertion order."""
    seats = sorted(total)
    if not rank:
        return seats
    if rank.startswith("descending(") and rank.endswith(")"):
        inner = rank[len("descending(") : -1].strip()
        if inner == "total":
            return sorted(seats, key=lambda s: (-float(total.get(s, 0)), s))
    if rank.startswith("ascending(") and rank.endswith(")"):
        inner = rank[len("ascending(") : -1].strip()
        if inner == "total":
            return sorted(seats, key=lambda s: (float(total.get(s, 0)), s))
    return seats


def is_session_finished(state: GameState) -> bool:
    return is_finished_session(state)


def is_finished_session(state: GameState) -> bool:
    return state.finished
