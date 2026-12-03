"""beating.turn: durak-style attack/defend loop (DUK-2.x).

The attacker plays a card onto the table (DUK-2.1). The defender covers
each attacked card with a higher card of the same suit (DUK-2.2) or, if
they cannot or choose not to, gives up and takes (DUK-2.4; DUK-2.3's
refill is folded into the automatic refill step before the next
decision). After a take the unbeaten table is swept to the defender's
hand (DUK-2.6 take) and roles stay; after every attack is beaten the
table clears and the defender becomes the attacker (DUK-2.6 swapRoles).
Other seats may throw in extra cards whose rank already sits on the
table, up to maxPerRank per rank (DUK-2.5). The deal ends when the first
hand empties (DUK-3.1).
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .context import build_ctx
from .engine import applier, handler
from .expr import evaluate_source
from .trick import _load_defs


def _rank(card: str) -> str:
    return card[:2] if card.startswith("10") else card[0]


def _suit(card: str) -> str:
    return card[-1]


def _rank_value(card: str) -> int:
    order = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
    return order.index(_rank(card))


def _params(state: Any) -> dict[str, Any]:
    from .engine import _current_phase

    params: dict[str, Any] = _current_phase(state).get("params", {})
    return params


def _step(state: Any, params: dict[str, Any]) -> int:
    return 1 if str(params.get("order", "clockwise")) == "clockwise" else -1


def _next_seat(state: Any, seat: int, step: int) -> int:
    return (seat + step) % int(state.num_seats)


def _attacker(state: Any) -> int:
    return int(state.mech.get("beat_attacker", 0))


def _defender(state: Any) -> int:
    return _next_seat(state, _attacker(state), _step(state, _params(state)))


def _table(state: Any) -> list[dict[str, Any]]:
    return list(state.mech.get("beat_table", []))


def _on_phase_enter(state: Any) -> Any:
    params = _params(state)
    expr = str(params.get("firstAttacker", "leftOfDealer"))
    state2, ctx = build_ctx(state)
    _load_defs(state2, ctx)
    first = int(evaluate_source(expr, ctx))
    # The card turned over at the deal (the trump) sits on the table for
    # the whole game; record it so pile clears can keep it in place.
    trump = state.mech.get("lastDealt")
    return replace(
        state,
        mech={**state.mech, "beat_attacker": first, "beat_table": [], "beat_trump": trump},
    )


def _ranks_on_table(table: list[dict[str, Any]]) -> set[str]:
    ranks: set[str] = set()
    for entry in table:
        if entry.get("attack"):
            ranks.add(_rank(entry["attack"]))
        if entry.get("defend"):
            ranks.add(_rank(entry["defend"]))
    return ranks


def _rank_on_table_count(table: list[dict[str, Any]], rank: str) -> int:
    n = 0
    for entry in table:
        if entry.get("attack") and _rank(entry["attack"]) == rank:
            n += 1
        if entry.get("defend") and _rank(entry["defend"]) == rank:
            n += 1
    return n


def _table_cap(params: dict[str, Any]) -> int | None:
    """The beating-pile size cap, when the ruleset declares one."""
    attack = params.get("attack", {})
    count = int(attack.get("count", 1))
    # A count above 1 in the attack params is the shared pile cap in the
    # standard durak ruleset ("to": "table", "count": 6 reads as: the
    # beating pile holds at most six cards). A plain count of 1 with no
    # throw-in ceiling means no pile cap.
    if count > 1:
        return count
    return None


def _can_beat(card: str, target: str, legal: Any) -> bool:
    if str(legal) == "higherSameSuit":
        return _suit(card) == _suit(target) and _rank_value(card) > _rank_value(target)
    return False


def _moves_for_seat(state: Any, params: dict[str, Any], seat: int) -> list[dict[str, Any]]:
    table = _table(state)
    hand = list(state.zones.cards_of("hand", seat))
    cap = _table_cap(params)
    moves: list[dict[str, Any]] = []
    if not table:
        # Open a fresh attack: any card (DUK-2.1).
        for card in hand:
            moves.append({"seat": seat, "attack": card})
        return moves
    pending = [e for e in table if e.get("defend") is None]
    throw = params.get("throwIn", {})
    throw_allowed = bool(throw.get("allowed"))
    max_per_rank = int(throw.get("maxPerRank", 4))
    for entry in pending:
        target = entry["attack"]
        for card in hand:
            if _can_beat(card, target, params.get("defend", {}).get("legal")):
                if cap is None or len(table) + 1 <= cap:
                    moves.append({"seat": seat, "defend": card, "against": target})
    if throw_allowed and seat != _defender(state):
        ranks = _ranks_on_table(table)
        for card in hand:
            rank = _rank(card)
            if rank not in ranks:
                continue
            if _rank_on_table_count(table, rank) >= max_per_rank:
                continue
            if cap is not None and len(table) + 1 > cap:
                continue
            moves.append({"seat": seat, "throwIn": card})
    if seat == _defender(state) and pending:
        # The defender may always give up (DUK-2.4); refill happens
        # automatically in the take resolution before the next decision.
        moves.append({"seat": seat, "call": "take"})
    return moves


def _seat_order(state: Any) -> list[int]:
    params = _params(state)
    step = _step(state, params)
    start = _attacker(state)
    order = []
    s = start
    for _ in range(int(state.num_seats)):
        order.append(s)
        s = _next_seat(state, s, step)
    return order


def _moves(state: Any, params: dict[str, Any]) -> list[dict[str, Any]]:
    table = _table(state)
    defender = _defender(state)
    if not table:
        return _moves_for_seat(state, params, _attacker(state))
    # Thrown-in cards that have not yet been answered join the defence
    # queue; the defender still owns every pending attack.
    pending = [e for e in table if e.get("defend") is None]
    if not pending:
        # All beaten: the defender clears (DUK-2.6). One no-choice move.
        return [{"seat": defender, "call": "clear"}]
    moves: list[dict[str, Any]] = []
    # Throw-ins come from the attacker only (DUK-2.5: "The attacker may
    # throw in extra cards"); they are bounded by maxPerRank and the
    # pile cap.
    throw = params.get("throwIn", {})
    if throw.get("allowed"):
        cap = _table_cap(params)
        max_per_rank = int(throw.get("maxPerRank", 4))
        ranks = _ranks_on_table(table)
        attacker = _attacker(state)
        hand = list(state.zones.cards_of("hand", attacker))
        for card in hand:
            rank = _rank(card)
            if rank not in ranks:
                continue
            if _rank_on_table_count(table, rank) >= max_per_rank:
                continue
            if cap is not None and len(table) + 1 > cap:
                continue
            moves.append({"seat": attacker, "throwIn": card})
    moves.extend(_moves_for_seat(state, params, defender))
    return moves


def legal_moves(state: Any, phase: dict[str, Any]) -> list[dict[str, Any]]:
    params = phase.get("params", {})
    return _moves(state, params)


def apply(state: Any, move: dict[str, Any], rng: Any) -> Any:
    params = _params(state)
    seat = int(move["seat"])
    table = _table(state)
    if move.get("attack") or move.get("throwIn"):
        card = str(move.get("attack") or move.get("throwIn"))
        zones = state.zones.put("hand", seat, state.zones.get("hand", seat).remove_all((card,)))
        zones = zones.put("table", None, zones.get("table", None).add(card, True))
        thrown = bool(move.get("throwIn"))
        table.append({"attack": card, "by": seat, "thrown": thrown})
        return replace(state, zones=zones, mech={**state.mech, "beat_table": table})
    if move.get("defend"):
        card = str(move["defend"])
        target = str(move["against"])
        zones = state.zones.put("hand", seat, state.zones.get("hand", seat).remove_all((card,)))
        zones = zones.put("table", None, zones.get("table", None).add(card, True))
        table = [e if e.get("attack") != target else {**e, "defend": card} for e in table]
        return replace(state, zones=zones, mech={**state.mech, "beat_table": table})
    if move.get("call") == "take":
        # Sweep the whole beating pile to the defender's hand (DUK-2.6
        # take) and empty the pile for the next beating round. The trump
        # card turned over at the deal stays on the table for the whole
        # game, so it is kept on the table and never swept.
        swept = [e["attack"] for e in table] + [e["defend"] for e in table if e.get("defend")]
        zones = state.zones.put("hand", seat, state.zones.get("hand", seat).extend(tuple(swept)))
        zones = zones.put("table", None, _pile_cleared(state, tuple(swept)))
        state = replace(state, zones=zones, mech={**state.mech, "beat_table": []})
        # The attacker keeps attacking; the defender took, so roles hold.
        state = _refill(state, params)
        return state
    if move.get("call") == "clear":
        # Table cleared: the defender becomes the attacker (DUK-2.6); the
        # beaten pile is discarded, leaving only the deal's trump card.
        zones = state.zones.put("table", None, _pile_cleared(state, None))
        state = replace(
            state,
            zones=zones,
            mech={**state.mech, "beat_table": [], "beat_attacker": seat},
        )
        state = _refill(state, params)
        return state
    return state


def _pile_cleared(state: Any, swept: tuple[str, ...] | None) -> Any:
    """Empty the pile but keep the deal's trump card on the table."""
    table_zone = state.zones.get("table", None)
    trump = state.mech.get("beat_trump")
    if trump and trump in table_zone.cards:
        if swept:
            table_zone = table_zone.remove_all(tuple(swept))
        return table_zone.remove_all(tuple(c for c in table_zone.cards if c != trump))
    return table_zone.clear()


def _refill(state: Any, params: dict[str, Any]) -> Any:
    """Top every hand back up to the deal count from the stock (DUK-2.3)."""
    refill = params.get("defend", {}).get("cannotBeat", {}).get("drawToRefill", {})
    if not refill:
        return state
    target = int(refill.get("target", 6))
    src = str(refill.get("from", "stock"))
    log = list(state.log)
    for s in range(int(state.num_seats)):
        hand = state.zones.get("hand", s)
        while len(hand.cards) < target:
            stock = state.zones.get(src, None)
            if not stock.cards:
                break
            zones = state.zones
            zones = zones.put(src, None, type(stock)(cards=stock.cards[:-1]))
            zones = zones.put("hand", s, zones.get("hand", s).extend((stock.cards[-1],)))
            state = replace(state, zones=zones)
            hand = state.zones.get("hand", s)
            log.append({"event": "refill", "seat": s, "count": 1})
    return replace(state, log=tuple(log))


def beating_done(state: Any) -> bool:
    params = _params(state)
    when = str(params.get("endDealWhen", "handEmpty"))
    if when == "handEmpty":
        # A deal may only end between rounds: an open beating pile would
        # otherwise be scored as hand cards that nobody can play. The
        # defender never leaves with a hand while the pile is open (a
        # take sweeps it), and the attacker's empty hand keeps the
        # defender answering the last attack before the deal closes.
        if _table(state):
            return False
        return any(len(state.zones.cards_of("hand", s)) == 0 for s in range(int(state.num_seats)))
    return False


handler("beating.turn")(legal_moves)
applier("beating.turn")(apply)
