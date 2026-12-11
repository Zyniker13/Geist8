"""fishing.capture: scopa-style play-and-capture turns.

On your turn you play exactly one card face up to the table. If its value
matches a single face-up card, or the sum of a set of two or more face-up
cards, you take that card (or set) into your pile; if nothing matches the
played card stays on the table. A capture that empties the table is a
sweep and the played card is recorded face up. When every hand is empty
the dealer deals three more to each until the stock is gone, and at the
end the last capturer collects any cards left on the table.
scopa.standard is the catalogue's only user so far.
"""

from __future__ import annotations

from dataclasses import replace
from itertools import combinations
from typing import Any

from .engine import applier, handler
from .expr import EvalContext
from .state import Card, GameState

# mech keys: cap_turn (seat to act), cap_last (last capturing seat or
# None), cap_done (deal finished).


def _params(state: GameState) -> dict[str, Any]:
    from .engine import _current_phase

    params: dict[str, Any] = _current_phase(state).get("params", {})
    return params


def _value_fn(state: GameState) -> Any:
    params = _params(state)
    name = str(params.get("capture", {}).get("value", ""))
    from .trick import _load_defs

    defs = state.ruleset.get("defs", {})
    src = defs.get(name)
    if src is None:
        raise ValueError(f"no capture def {name!r}")
    return _load_defs, src  # placeholder, replaced below


def _capture_value(state: GameState, card: Card) -> int:
    """Evaluate the ruleset's captureValue def for one card (memoized)."""
    from .trick import _def_fn

    cache = state.mech.get("cap_cache")
    if not isinstance(cache, dict):
        cache = {}
    if card in cache:
        return int(cache[card])
    params = _params(state)
    name = str(params.get("capture", {}).get("value", ""))
    fn = _def_fn(state, name)
    value = int(fn(card))
    cache[card] = value
    return value


def _bind_c(ctx: EvalContext, card: Card) -> EvalContext:
    outer = ctx.lookup
    ctx.lookup = lambda n: card if n == "c" else outer(n)
    return ctx


def _leader_from(state: GameState) -> int:
    """firstPlayer: a literal seat or left(dealer, 1) — one to dealer's left."""
    src = str(_params(state).get("firstPlayer", "left(dealer, 1)"))
    if src.startswith("left(dealer"):
        return (state.dealer + 1) % state.num_seats
    if src.isdigit():
        return int(src)
    return (state.dealer + 1) % state.num_seats


def on_phase_enter(state: GameState) -> GameState:
    first = _leader_from(state)
    return replace(
        state,
        mech={
            **state.mech,
            "cap_turn": state.mech.get("cap_turn", first),
            "cap_last": None,
            "cap_cache": {},
        },
    )


def _sets_summing(state: GameState, target: int) -> list[tuple[Card, ...]]:
    """All table subsets of 2+ cards whose capture values sum to target."""
    table = tuple(state.zones.cards_of("table", None))
    vals = {c: _capture_value(state, c) for c in table}
    found: list[tuple[Card, ...]] = []
    for size in range(2, len(table) + 1):
        for combo in combinations(table, size):
            if sum(vals[c] for c in combo) == target:
                found.append(combo)
    return found


def _capture_target(state: GameState, value: int) -> int:
    """The table-sum a played card of `value` captures (decision 0050).

    The default capture (Scopa) matches the played card's own value. A
    `capture.match: "complement"` ruleset (Escoba) captures the set of table
    cards whose values sum to a fixed target minus the played card's value —
    the played card plus the captured set total the target (15).
    """
    params = _params(state)
    match = str(params.get("capture", {}).get("match", ""))
    if match == "complement":
        target = int(params.get("capture", {}).get("target", 15))
        return target - value
    return value


def _capture_singles(state: GameState, target: int) -> list[Card]:
    """Single face-up cards whose capture value equals target."""
    return [c for c in state.zones.cards_of("table", None) if _capture_value(state, c) == target]


def legal_moves(state: GameState, _phase: dict[str, Any]) -> list[dict[str, Any]]:
    seat = int(state.mech.get("cap_turn", 0))
    hand = tuple(state.zones.cards_of("hand", seat))
    if not hand:
        # An empty-handed seat cannot act; skip it (the deal is ending for
        # that seat) so play continues with the seats that still hold cards.
        step = -1 if _params(state).get("turnOrder") == "right" else 1
        for _ in range(int(state.num_seats) - 1):
            seat = (seat + step) % state.num_seats
            hand = tuple(state.zones.cards_of("hand", seat))
            if hand:
                break
    moves: list[dict[str, Any]] = []
    for card in sorted(hand):
        value = _capture_value(state, card)
        target = _capture_target(state, value)
        singles = _capture_singles(state, target)
        sets_ = _sets_summing(state, target)
        if singles or sets_:
            if singles:
                moves.append({"seat": seat, "play": card, "capture": list(singles[:1])})
            for group in sets_[:3]:
                moves.append({"seat": seat, "play": card, "capture": list(group)})
        else:
            moves.append({"seat": seat, "play": card})
    return moves


def apply_move(state: GameState, move: dict[str, Any], rng: Any) -> GameState:
    params = _params(state)
    seat = int(move["seat"])
    card = str(move["play"])
    hand = state.zones.get("hand", seat)
    table = state.zones.get("table", None)
    zones = state.zones.put("hand", seat, hand.remove_all((card,)))
    captured = tuple(str(c) for c in move.get("capture", ()))
    if captured:
        zones = zones.put("table", None, table.remove_all(captured))
        pile = state.zones.get("pile", seat)
        zones = zones.put("pile", seat, pile.extend(captured))
        state = replace(state, zones=zones)
        sweeps = dict(state.vars["seat"].get("sweeps", {}))
        cards = dict(state.vars["seat"].get("cards", {}))
        coins = dict(state.vars["seat"].get("coins", {}))
        cards[seat] = int(cards.get(seat, 0)) + len(captured)
        coins[seat] = int(coins.get(seat, 0)) + sum(1 for c in captured if c[1] == "D")
        if not state.zones.cards_of("table", None):
            sweeps[seat] = int(sweeps.get(seat, 0)) + 1
            zones = state.zones.put("pile", seat, zones.get("pile", seat).extend((card,)))
            state = replace(state, zones=zones)
        else:
            zones = state.zones.put("table", None, zones.get("table", None).extend((card,)))
            state = replace(state, zones=zones)
        state = replace(state, mech={**state.mech, "cap_last": seat})
        state = _bump(state, sweeps, cards, coins)
        entry = {"event": "capture", "seat": seat, "card": card, "took": list(captured)}
        state = replace(state, log=state.log + (entry,))
    else:
        zones = zones.put("table", None, table.extend((card,)))
        state = replace(state, zones=zones)
        state = replace(state, log=state.log + ({"event": "play", "seat": seat, "card": card},))
    step = -1 if _params(state).get("turnOrder") == "right" else 1
    nxt = (seat + step) % state.num_seats
    state = replace(state, mech={**state.mech, "cap_turn": nxt})
    state = _refill_hands(state, params)
    return state


def _bump(
    state: GameState, sweeps: dict[int, int], cards: dict[int, int], coins: dict[int, int]
) -> GameState:
    seat_vars = dict(state.vars["seat"])
    seat_vars["sweeps"] = sweeps
    seat_vars["cards"] = cards
    seat_vars["coins"] = coins
    vars_ = dict(state.vars)
    vars_["seat"] = seat_vars
    return replace(state, vars=vars_)


def _refill_hands(state: GameState, params: dict[str, Any]) -> GameState:
    """staggeredDeal: when every hand is empty deal `refill` more each."""
    staggered = params.get("staggeredDeal") or {}
    if not staggered:
        return state
    if any(state.zones.cards_of("hand", s) for s in range(int(state.num_seats))):
        return state
    each = int(staggered.get("refill", 3))
    for _s in range(int(state.num_seats)):
        for _i in range(each):
            stock = state.zones.get("stock", None)
            if not stock.cards:
                return state
            card = stock.cards[0]
            zones = state.zones.put("stock", None, stock.remove_all((card,)))
            zones = zones.put("hand", _s, zones.get("hand", _s).add(card))
            state = replace(state, zones=zones)
    state = replace(state, log=state.log + ({"event": "refill", "each": each},))
    return state


def capture_done(state: GameState) -> bool:
    params = _params(state)
    when = str(params.get("endDealWhen", "stockEmptyAndHandsEmpty"))
    if when != "stockEmptyAndHandsEmpty":
        return False
    stock_empty = not state.zones.cards_of("stock", None)
    hands_empty = all(not state.zones.cards_of("hand", s) for s in range(int(state.num_seats)))
    return stock_empty and hands_empty


def _leftover(state: GameState, params: dict[str, Any]) -> GameState:
    """End of deal: the last capturer collects the remaining table."""
    leftover = params.get("leftover") or {}
    if not leftover:
        return state
    last = state.mech.get("cap_last")
    if last is None:
        last = 0
    table = tuple(state.zones.cards_of("table", None))
    if not table:
        return state
    zones = state.zones.put("table", None, state.zones.get("table", None).remove_all(table))
    zones = zones.put("pile", int(last), zones.get("pile", int(last)).extend(table))
    state = replace(state, zones=zones)
    cards = dict(state.vars["seat"].get("cards", {}))
    coins = dict(state.vars["seat"].get("coins", {}))
    cards[int(last)] = int(cards.get(int(last), 0)) + len(table)
    coins[int(last)] = int(coins.get(int(last), 0)) + sum(1 for c in table if c[1] == "D")
    state = _bump(state, dict(state.vars["seat"].get("sweeps", {})), cards, coins)
    entry = {"event": "leftover", "seat": int(last), "count": len(table)}
    state = replace(state, log=state.log + (entry,))
    return state


def finish_deal(state: GameState) -> GameState:
    """Called by the engine when the capture loop ends: leftover collection."""
    return _leftover(state, _params(state))


handler("fishing.capture")(legal_moves)
applier("fishing.capture")(apply_move)
