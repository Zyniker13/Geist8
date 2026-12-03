"""war.round and beggar.turn: pile-reveal family mechanics.

war (war.round): each seat reveals the top card of their hand face up
each round; the higher rank takes all revealed cards (WR-2.1/2.2). On a
tie each seat pays three face-down and one face-up and the higher of the
face-up cards takes the whole pile; a seat that cannot pay loses (WR-2.3).
The deal ends when one seat holds all cards; `actionCap.maxRounds` bounds
the round count.

beggar-my-neighbor (beggar.turn): seats in turn play the top card of
their hand to a shared table (BMN-2.1/3.1). A rank matching the previous
top takes the whole table into the hand and draws one from the stock
(BMN-3.2); a non-match passes the table pile to the next seat (BMN-3.3).
The deal ends when the stock is exhausted (end.when stockCount() == 0);
the player holding the most cards wins.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .engine import applier, handler
from .state import Card, GameState

_MECH_WAR = "war.round"
_MECH_BEG = "beggar.turn"


def _params(state: GameState) -> dict[str, Any]:
    from .engine import _current_phase

    params: dict[str, Any] = _current_phase(state).get("params", {})
    return params


def _rank_of(card: Card) -> str:
    return card[:2] if card.startswith("10") else card[0]


def _rank_value(card: Card) -> int:
    order = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]
    return order.index(_rank_of(card))


def _holding(state: GameState) -> list[int]:
    return [len(state.zones.cards_of("hand", s)) for s in range(int(state.num_seats))]


# --- war.round -----------------------------------------------------------


def war_enter(state: GameState) -> GameState:
    return replace(state, mech={**state.mech, "war_round": 0, "war_pile": []})


def war_done(state: GameState) -> bool:
    params = _params(state)
    cap = int(params.get("actionCap", {}).get("maxRounds", 10**6))
    if int(state.mech.get("war_round", 0)) >= cap:
        return True
    holding = _holding(state)
    empty = sum(1 for n in holding if n == 0)
    if empty >= 1:
        return True
    return False


def war_moves(state: GameState, _phase: dict[str, Any]) -> list[dict[str, Any]]:
    # The round runs one move at a time: seat by seat reveals (or pays a
    # war), then the engine resolves the winner. One no-choice move per
    # step keeps replays exact.
    pile = list(state.mech.get("war_pile", []))
    # Rotation like trick-play: the seat after the last revealer acts next,
    # skipping seats with no cards. war_turn is only a fallback.
    if pile:
        turn = int(pile[-1].get("seat", -1))
        for _i in range(int(state.num_seats)):
            turn = (turn + 1) % int(state.num_seats)
            if state.zones.cards_of("hand", turn):
                break
        # Nobody can reveal (every hand is empty): once all war payments
        # are in, the pile resolves on its own — no fresh reveal needed.
        if not state.zones.cards_of("hand", turn):
            return []
    else:
        turn = int(state.mech.get("war_turn", 0))
        if not state.zones.cards_of("hand", turn):
            for _i in range(int(state.num_seats)):
                turn = (turn + 1) % int(state.num_seats)
                if state.zones.cards_of("hand", turn):
                    break
    hand = state.zones.cards_of("hand", turn)
    if not hand:
        return [{"seat": turn, "call": "out"}]
    war_pending = any(e.get("war") is True and not e.get("paid", False) for e in pile) and not any(
        e.get("paid", False) and e.get("seat") == turn for e in pile
    )
    if pile and war_pending and int(state.num_seats) == 2:
        # War tie: pay 3 face down + 1 face up if possible (WR-2.3).
        if len(hand) < 4:
            return [{"seat": turn, "call": "cannotPay"}]
        return [{"seat": turn, "pay": list(hand[:4])}]
    return [{"seat": turn, "reveal": hand[0]}]


def war_apply(state: GameState, move: dict[str, Any], _rng: Any) -> GameState:
    seat = int(move["seat"])
    if move.get("call") == "out":
        state = replace(state, mech={**state.mech, "war_turn": (seat + 1) % state.num_seats})
        return replace(state, log=state.log + ({"event": "out", "seat": seat},))
    if move.get("call") == "cannotPay":
        # A seat that cannot pay a war loses everything revealed so far
        # to the other side (WR-2.3 cannotPayLoses).
        pile = list(state.mech.get("war_pile", []))
        other = (seat + 1) % state.num_seats
        taken = [entry["card"] for entry in pile]
        zones = state.zones.put(
            "taken", other, state.zones.get("taken", other).extend(tuple(taken))
        )
        state = replace(state, zones=zones, mech={**state.mech, "war_pile": []})
        return replace(state, log=state.log + ({"event": "forfeit", "seat": seat},))
    if move.get("pay") is not None:
        cards = [str(c) for c in move["pay"]]
        hand = state.zones.get("hand", seat)
        zones = state.zones.put("hand", seat, hand.remove_all(tuple(cards)))
        pile = list(state.mech.get("war_pile", []))
        # Payment is per-seat: append the payer's entry so each seat that
        # tied pays its own three face-down + one face-up.
        pile.append({"seat": seat, "paid": True, "warcards": cards})
        state = replace(state, zones=zones, mech={**state.mech, "war_pile": pile})
        return replace(state, log=state.log + ({"event": "war", "seat": seat, "cards": cards},))
    card = str(move["reveal"])
    hand = state.zones.get("hand", seat)
    zones = state.zones.put("hand", seat, hand.remove_all((card,)))
    pile = list(state.mech.get("war_pile", []))
    entry: dict[str, Any] = {"seat": seat, "card": card}
    # The paid war entry keeps its own "warcards"; war_resolve walks the
    # whole pile, so copying them onto reveal entries would count twice.
    pile.append(entry)
    # A tie compares against the last REVEAL in the pile (payment and
    # out entries have no card).
    prev = next((e for e in reversed(pile[:-1]) if "card" in e), None)
    war_flag = (
        prev is not None
        and pile[-1].get("war") is not True
        and _rank_value(prev["card"]) == _rank_value(card)
    )
    if war_flag:
        entry["war"] = True
        pile = pile[:-1] + [entry]
    state = replace(
        state,
        zones=zones,
        mech={**state.mech, "war_pile": pile, "war_turn": (seat + 1) % state.num_seats},
    )
    return replace(state, log=state.log + ({"event": "reveal", "seat": seat, "card": card},))


def war_resolve(state: GameState) -> GameState:
    """After every seat has revealed, award the pile to the highest rank."""
    pile = list(state.mech.get("war_pile", []))
    if not pile:
        return state
    war_entries = [e for e in pile if e.get("war") is True]
    if war_entries:
        # Every tied seat must pay before the pile resolves. A seat that
        # could not pay is routed through cannotPay/forfeit instead, so a
        # paid payment entry proves that seat paid.
        paid_seats = {e["seat"] for e in pile if e.get("paid", False)}
        for e in war_entries:
            if int(e["seat"]) not in paid_seats:
                return state
    reveals = [entry for entry in pile if "card" in entry]
    # A final face-up card per paying seat is required after payment,
    # unless no seat can act any more (both hands empty): then the tie
    # cannot grow and the pile must resolve to end the deal (WR-4.1).
    can_act = any(len(state.zones.cards_of("hand", s)) >= 4 for s in range(int(state.num_seats)))
    if len(reveals) < state.num_seats and can_act:
        return state
    top = max(_rank_value(e["card"]) for e in reveals)
    winners = [e for e in reveals if _rank_value(e["card"]) == top]
    if len(winners) > 1 and can_act:
        # Another tie: keep the pile and start a war next round.
        return state
    seat = int(winners[0]["seat"])
    taken_cards = [e["card"] for e in reveals]
    for e in pile:
        taken_cards.extend(e.get("warcards", []))
    zones = state.zones.put(
        "taken", seat, state.zones.get("taken", seat).extend(tuple(taken_cards))
    )
    state = replace(
        state,
        zones=zones,
        mech={**state.mech, "war_pile": [], "war_round": int(state.mech.get("war_round", 0)) + 1},
    )
    return replace(
        state, log=state.log + ({"event": "take", "seat": seat, "count": len(taken_cards)},)
    )


def war_pass_back(state: GameState) -> GameState:
    """Once the pile resolves, hand the turn back to the first holder."""
    for s in range(int(state.num_seats)):
        if state.zones.cards_of("hand", s):
            return replace(state, mech={**state.mech, "war_turn": s})
    return state


# --- beggar.turn ---------------------------------------------------------


def beg_enter(state: GameState) -> GameState:
    return replace(state, mech={**state.mech, "beg_turn": 0, "beg_round": 0})


def beg_done(state: GameState) -> bool:
    params = _params(state)
    cap = int(params.get("actionCap", {}).get("maxRounds", 10**6))
    if int(state.mech.get("beg_round", 0)) >= cap:
        return True
    return not state.zones.cards_of("stock")


def beg_moves(state: GameState, _phase: dict[str, Any]) -> list[dict[str, Any]]:
    seat = int(state.mech.get("beg_turn", 0))
    hand = state.zones.cards_of("hand", seat)
    if not hand:
        # Out of cards entirely: the seat cannot act.
        return [{"seat": seat, "call": "out"}]
    return [{"seat": seat, "play": hand[0]}]


def beg_apply(state: GameState, move: dict[str, Any], _rng: Any) -> GameState:
    seat = int(move["seat"])
    if move.get("call") == "out":
        state = replace(state, mech={**state.mech, "beg_turn": (seat + 1) % state.num_seats})
        return replace(state, log=state.log + ({"event": "out", "seat": seat},))
    card = str(move["play"])
    hand = state.zones.get("hand", seat)
    zones = state.zones.put("hand", seat, hand.remove_all((card,)))
    table = list(state.zones.cards_of("table", None))
    prev_top = table[-1] if table else None
    table.append(card)
    zones = zones.put("table", None, state.zones.get("table", None).extend((card,)))
    state = replace(state, zones=zones)
    matched = prev_top is not None and _rank_of(prev_top) == _rank_of(card)
    if matched:
        # takeAll to hand, draw 1 from stock (BMN-3.2)
        taken = list(state.zones.cards_of("table", None))
        zones = state.zones.put(
            "table", None, state.zones.get("table", None).remove_all(tuple(taken))
        )
        zones = zones.put("hand", seat, state.zones.get("hand", seat).extend(tuple(taken)))
        stock = list(state.zones.cards_of("stock", None))
        if stock:
            draw = stock[0]
            zones = zones.put("stock", None, state.zones.get("stock", None).remove_all((draw,)))
            zones = zones.put("hand", seat, zones.get("hand", seat).extend((draw,)))
        state = replace(state, zones=zones)
        return replace(state, log=state.log + ({"event": "match", "seat": seat, "card": card},))
    # onNoMatch: pass the pile to the next seat (BMN-3.3) — the pile stays
    # on the table but the next seat now plays onto it; the pass marks the
    # pot as owed to the next seat, who takes it on their own match.
    nxt = (seat + 1) % state.num_seats
    return replace(
        state,
        mech={**state.mech, "beg_turn": nxt, "beg_round": int(state.mech.get("beg_round", 0)) + 1},
        log=state.log + ({"event": "play", "seat": seat, "card": card},),
    )


def beg_pass_back(state: GameState) -> GameState:
    for s in range(int(state.num_seats)):
        if state.zones.cards_of("hand", s):
            return replace(state, mech={**state.mech, "beg_turn": s})
    return state


handler(_MECH_WAR)(war_moves)
applier(_MECH_WAR)(war_apply)
handler(_MECH_BEG)(beg_moves)
applier(_MECH_BEG)(beg_apply)
