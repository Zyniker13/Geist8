"""climbing.round: president-style beat-or-pass turns.

A player leads a single card or a set of equal-rank cards; each following
seat may pass or beat it with a higher rung of the same size (the deck's
own rank order decides "higher"); when everyone else has passed the pile
is set aside and the last player to play leads again. Passing never costs
your turn's future right to play. The deal ends when a seat's hand empties
(endDealWhen: handEmpty). President.standard is the catalogue's only user
so far.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .engine import applier, handler
from .state import Card, GameState

# mech keys: climb_turn (seat to act), climb_lead (current rung: a dict
# with seat/size/rank), climb_passes (consecutive passes since last play),
# climb_done (deal finished).


def _params(state: GameState) -> dict[str, Any]:
    from .engine import _current_phase

    params: dict[str, Any] = _current_phase(state).get("params", {})
    return params


def _rank_of(card: Card) -> str:
    return card[:2] if card.startswith("10") else card[0]


def _rank_higher(state: GameState, a: str, b: str) -> bool:
    """True when rank a beats rank b under the ruleset's declared order.

    When the ruleset declares the named order for its game (president:
    2,A,K,...,3 with the strongest rank first — the catalogue's only
    climbing ruleset), the declaration is authoritative and "stronger"
    means EARLIER in the list. Without a declaration, the deck's own
    rank ladder decides (french-52 is A-low, so the fallback keeps
    president's two-high ladder for undeclared climbing rulesets).
    """
    declared = (
        state.ruleset.get("orders", {}).get("natural") if isinstance(state.ruleset, dict) else None
    )
    if isinstance(declared, list) and a in declared and b in declared:
        return declared.index(a) < declared.index(b)
    # The deck ladder is a building/sorting order (french-52 is A-low), not
    # president's capture order — never trust it here; fall through.
    # Fallback: president's own ladder, two high down to three.
    ladder = ("3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A", "2")
    return ladder.index(a) > ladder.index(b)


def _count_groups(hand: tuple[Card, ...]) -> dict[str, int]:
    ranks: dict[str, int] = {}
    for c in hand:
        ranks[_rank_of(c)] = ranks.get(_rank_of(c), 0) + 1
    return ranks


def _leader_from(state: GameState, params: dict[str, Any]) -> int:
    src = str(params.get("firstLeader", "leftOfDealer"))
    if src == "leftOfDealer":
        return (state.dealer + 1) % state.num_seats
    return int(state.mech.get("climb_turn", state.dealer))


def on_phase_enter(state: GameState) -> GameState:
    params = _params(state)
    leader = _leader_from(state, params)
    return replace(
        state,
        mech={
            **state.mech,
            "climb_turn": leader,
            "climb_lead": None,
            "climb_passes": 0,
        },
    )


def _beats(state: GameState, cards: tuple[Card, ...], lead: dict[str, Any]) -> bool:
    size = int(lead["size"])
    if len(cards) != size:
        return False
    ranks = set(_rank_of(c) for c in cards)
    if len(ranks) != 1:
        return False
    return _rank_higher(state, ranks.pop(), str(lead["rank"]))


def _same_size_sets(hand: tuple[Card, ...], size: int) -> list[tuple[Card, ...]]:
    groups: dict[str, list[Card]] = {}
    for c in hand:
        groups.setdefault(_rank_of(c), []).append(c)
    return [tuple(g[:size]) for g in groups.values() if len(g) >= size]


def legal_moves(state: GameState, _phase: dict[str, Any]) -> list[dict[str, Any]]:
    params = _params(state)
    seat = int(state.mech.get("climb_turn", 0))
    hand = tuple(state.zones.cards_of("hand", seat))
    lead = state.mech.get("climb_lead")
    moves: list[dict[str, Any]] = []
    if lead is None:
        # Leading: any single or any equal-rank set (PRE-2.1).
        ranks = _count_groups(hand)
        for rank, n in ranks.items():
            for take in range(1, n + 1):
                cards = tuple(c for c in hand if _rank_of(c) == rank)[:take]
                moves.append({"seat": seat, "play": list(cards)})
    else:
        size = int(lead["size"])
        for group in _same_size_sets(hand, size):
            if _beats(state, group, lead):
                moves.append({"seat": seat, "play": list(group)})
        if params.get("pass", {}).get("alwaysAllowed", True):
            moves.append({"seat": seat, "call": "pass"})
    return moves


def apply_move(state: GameState, move: dict[str, Any], rng: Any) -> GameState:
    seat = int(move["seat"])
    if move.get("call") == "pass":
        state = replace(
            state,
            mech={
                **state.mech,
                "climb_turn": (seat + 1) % state.num_seats,
                "climb_passes": int(state.mech.get("climb_passes", 0)) + 1,
            },
        )
        return replace(state, log=state.log + ({"event": "pass", "seat": seat},))
    cards = tuple(str(c) for c in move.get("play", ()))
    lead = state.mech.get("climb_lead")
    size = int(lead["size"]) if lead else len(cards)
    hand = state.zones.get("hand", seat)
    table = state.zones.get("table", None)
    zones = state.zones.put("hand", seat, hand.remove_all(cards))
    zones = zones.put("table", None, table.extend(cards))
    state = replace(state, zones=zones)
    state = replace(
        state,
        mech={
            **state.mech,
            "climb_turn": (seat + 1) % state.num_seats,
            "climb_passes": 0,
            "climb_lead": {"seat": seat, "size": size, "rank": _rank_of(cards[0])},
        },
    )
    return replace(state, log=state.log + ({"event": "play", "seat": seat, "cards": list(cards)},))


def round_finished(state: GameState) -> bool:
    """Everyone else passed: the pile is set aside and the leader plays on."""
    params = _params(state)
    n = int(state.num_seats)
    passes = int(state.mech.get("climb_passes", 0))
    if passes < n - 1:
        return False
    if params.get("roundEndsWhen") != "allOthersPassed":
        return False
    return True


def _close_round(state: GameState) -> GameState:
    params = _params(state)
    lead = state.mech.get("climb_lead") or {}
    leader = int(lead.get("seat", state.mech.get("climb_turn", 0)))
    table = tuple(state.zones.cards_of("table", None))
    if table:
        move_to = (params.get("onRoundEnd") or [{}])[0].get("move", {})
        src = str(move_to.get("from", "table"))
        dst = str(move_to.get("to", "discarded"))
        zones = state.zones.put(src, None, state.zones.get(src, None).remove_all(table))
        zones = zones.put(dst, None, zones.get(dst, None).extend(table))
        state = replace(state, zones=zones)
        state = replace(state, log=state.log + ({"event": "pileAside", "count": len(table)},))
    return replace(
        state,
        mech={**state.mech, "climb_turn": leader, "climb_lead": None, "climb_passes": 0},
    )


def climb_done(state: GameState) -> bool:
    params = _params(state)
    if str(params.get("endDealWhen", "handEmpty")) != "handEmpty":
        return False
    return any(len(state.zones.cards_of("hand", s)) == 0 for s in range(int(state.num_seats)))


def advance(state: GameState, rng: Any) -> GameState:
    """Round-close bookkeeping; the engine's _advance calls this each move."""
    if round_finished(state):
        state = _close_round(state)
    if climb_done(state):
        # A hand emptied: that seat is the deal's winner (first out).
        for s in range(int(state.num_seats)):
            if not state.zones.cards_of("hand", s) and state.mech.get("winner") is None:
                state = replace(state, mech={**state.mech, "winner": s})
                state = replace(state, log=state.log + ({"event": "goOut", "seat": s},))
                break
    return state


handler("climbing.round")(legal_moves)
applier("climbing.round")(apply_move)
