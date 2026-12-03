"""melding.turn: rummy-style turns — draw (stock or discard), lay melds,
discard, go out by melding the whole hand or knocking under a deadwood
limit; an exhausted stock ends the deal with lowest deadwood winning.

The catalogue's rummy rulesets (rummy.standard, gin-rummy.standard,
five-hundred-rummy.standard) share this mechanic. Melds follow each
ruleset's rules (sets of three-plus of a rank, runs of three-plus of a
suit in sequence with aces low, no king-ace wrap). Deadwood is the
point value of cards not in melds, per the ruleset's cardValue def.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import replace
from typing import Any

from .context import build_ctx
from .engine import applier, handler
from .state import GameState
from .trick import _load_defs

RANKS = ("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")


def _rank(card: str) -> str:
    return card[:2] if card.startswith("10") else card[0]


def _suit(card: str) -> str:
    return card[-1]


_CARD_VALUE_CACHE: dict[str, dict[str, int]] = {}


def _card_value(state: GameState, card: str) -> int:
    """The ruleset's cardValue def, or the standard rummy values.

    Cached per ruleset: the def is a pure function of the card, so values
    never change across deals or seats.
    """
    rid = state.ruleset_id
    cache = _CARD_VALUE_CACHE.setdefault(rid, {})
    if card in cache:
        return cache[card]
    _, ctx = build_ctx(state)
    _load_defs(state, ctx)
    cv = ctx.functions.get("cardValue")
    value: int
    if cv is not None:
        try:
            value = int(cv(card))
        except Exception:
            value = _default_value(card)
    else:
        value = _default_value(card)
    cache[card] = value
    return value


def _default_value(card: str) -> int:
    r = _rank(card)
    if r in ("J", "Q", "K"):
        return 10
    if r == "A":
        return 1
    return RANKS.index(r) + 1


def all_melds(cards: tuple[str, ...], kinds: set[str]) -> list[tuple[str, ...]]:
    """Every maximal meld in `cards` (sets and/or runs)."""
    melds: list[tuple[str, ...]] = []
    if "set" in kinds:
        by_rank: Counter[str] = Counter(_rank(c) for c in cards)
        for r, n in by_rank.items():
            if n >= 3:
                melds.append(tuple(sorted(c for c in cards if _rank(c) == r)))
    if "run" in kinds:
        by_suit: dict[str, list[str]] = {}
        for c in cards:
            by_suit.setdefault(_suit(c), []).append(_rank(c))
        for suit, ranks in by_suit.items():
            seq = sorted((r for r in RANKS if r in ranks), key=RANKS.index)
            cur: list[str] = []
            for r in seq:
                if cur and RANKS.index(r) == RANKS.index(cur[-1]) + 1:
                    cur.append(r)
                else:
                    if len(cur) >= 3:
                        melds.append(tuple(f"{x}{suit}" for x in cur))
                    cur = [r]
            if len(cur) >= 3:
                melds.append(tuple(f"{x}{suit}" for x in cur))
    return melds


def best_melds(
    state: GameState, cards: tuple[str, ...], kinds: set[str]
) -> tuple[tuple[tuple[str, ...], ...], int]:
    """Greedy disjoint meld cover maximizing melded value; returns (melds, deadwood)."""
    ranked = sorted(
        all_melds(cards, kinds),
        key=lambda m: sum(_card_value(state, c) for c in m),
        reverse=True,
    )
    chosen: list[tuple[str, ...]] = []
    used: set[str] = set()
    for m in ranked:
        if not (set(m) & used):
            chosen.append(m)
            used |= set(m)
    deadwood = sum(_card_value(state, c) for c in cards if c not in used)
    return tuple(chosen), deadwood


def _turn_owner(state: GameState) -> int:
    return int(state.mech.get("meld_turn", 0))


def _params(state: GameState) -> dict[str, Any]:
    from .engine import _current_phase

    params: dict[str, Any] = _current_phase(state).get("params", {})
    return params


def on_phase_enter(state: GameState) -> GameState:
    params = _params(state)
    from .expr import evaluate_source

    state2, ctx = build_ctx(state)
    _load_defs(state2, ctx)
    first = int(evaluate_source(str(params.get("firstPlayer", "left(dealer, 1)")), ctx))
    return replace(state, mech={**state.mech, "meld_turn": first, "meld_step": "draw"})


def _stock_empty(state: GameState, params: dict[str, Any]) -> bool:
    stock_from = str(params.get("draw", {}).get("from", "stock"))
    return not state.zones.cards_of(stock_from, None)


def legal_meld_moves(state: GameState, _phase: dict[str, Any]) -> list[dict[str, Any]]:
    params = _params(state)
    seat = _turn_owner(state)
    hand = tuple(state.zones.cards_of("hand", seat))
    if state.mech.get("meld_step") == "draw":
        moves: list[dict[str, Any]] = []
        draw = params.get("draw", {})
        if draw.get("orDiscard") and state.zones.cards_of(str(draw["orDiscard"]), None):
            top = state.zones.cards_of(str(draw["orDiscard"]), None)[-1]
            # Take the discard when it completes a meld with the hand
            # (deterministic and legal for the naive policy).
            trial = tuple(sorted(hand + (top,)))
            kinds = set(params.get("melds", []))
            if all_melds(trial, kinds) and not all_melds(hand, kinds):
                moves.append({"seat": seat, "draw": str(draw["orDiscard"])})
            elif draw.get("pickupPile") and _discard_pile(state, draw) > 2:
                # five-hundred rummy: taking the pile is legal, but a naive
                # policy that always takes it ping-pongs the top card forever
                # (both players re-discard it). Only take a pile of 3+ cards
                # — big enough that it usually advances toward a meld.
                moves.append({"seat": seat, "draw": str(draw["orDiscard"])})
        moves.append({"seat": seat, "draw": str(draw.get("from", "stock"))})
        return moves
    # Act step: lay the greedy melds, then discard the highest deadwood card,
    # or knock when the ruleset allows and deadwood is under the limit.
    kinds = set(params.get("melds", []))
    melds, deadwood = best_melds(state, hand, kinds)
    moves = []
    if melds:
        moves.append({"seat": seat, "meld": [list(m) for m in melds]})
    elif hand:
        hi = max(hand, key=lambda c: (_card_value(state, c), c))
        moves.append({"seat": seat, "discard": hi})
    knock = params.get("knock", {})
    if knock and hand:
        laid = tuple(state.mech.get("meld_last", []))
        _, dw_after = best_melds(state, tuple(sorted(set(hand) - set(laid))), kinds)
        limit_src = knock.get("maxDeadwood", 0)
        if isinstance(limit_src, str) and limit_src.startswith("options."):
            limit = int(state.options.get(limit_src.split(".", 1)[1], 0))
        else:
            limit = int(limit_src)
        if limit and dw_after <= limit:
            moves.append({"seat": seat, "knock": True})
    return moves or [{"seat": seat, "call": "pass"}]


def _record_deadwood(state: GameState, params: dict[str, Any]) -> GameState:
    """Refresh every seat's deadwood var from the current meld cover."""
    kinds = set(params.get("melds", []))
    table: dict[int, int] = {}
    for s in range(state.num_seats):
        h = tuple(state.zones.cards_of("hand", s))
        _, dw = best_melds(state, h, kinds)
        table[s] = dw
    return replace(state, vars={**state.vars, "seat": {**state.vars["seat"], "deadwood": table}})


def _discard_pile(state: GameState, draw: dict[str, Any]) -> int:
    return len(state.zones.cards_of(str(draw["orDiscard"]), None))


def apply_meld_move(state: GameState, move: dict[str, Any], rng: Any) -> GameState:
    params = _params(state)
    seat = int(move["seat"])
    if state.mech.get("meld_step") == "draw":
        draw = params.get("draw", {})
        source = str(move["draw"])
        if source == draw.get("orDiscard") and draw.get("pickupPile"):
            # five-hundred: the whole discard pile goes into the hand.
            pile = tuple(state.zones.cards_of(source, None))
            zones = state.zones.put(source, None, state.zones.get(source, None).remove_all(pile))
            zones = zones.put("hand", seat, zones.get("hand", seat).extend(pile))
            state = replace(state, zones=zones)
            state = replace(
                state,
                log=state.log
                + ({"event": "draw", "seat": seat, "from": source, "count": len(pile)},),
            )
        else:
            hand = state.zones.get("hand", seat)
            stock = state.zones.get(source, None)
            card = stock.cards[-1] if stock.cards else None
            if card is not None:
                zones = state.zones.put(source, None, stock.take_top(1)[0])
                zones = zones.put("hand", seat, hand.add(card))
                state = replace(state, zones=zones)
                state = replace(
                    state,
                    log=state.log
                    + ({"event": "draw", "seat": seat, "from": source, "card": card},),
                )
        state = replace(state, mech={**state.mech, "meld_step": "act"})
        # The stock can empty on the draw that takes its last card; record
        # deadwood now so the score phase sees fresh values for every seat.
        if _stock_empty(state, params) and params.get("stockExhausted", {}).get("endDeal"):
            state = _record_deadwood(state, params)
            dw = state.vars["seat"].get("deadwood", {})
            if dw and "winner" not in state.mech:
                low = min(dw, key=lambda s: dw[s])
                state = replace(state, mech={**state.mech, "winner": int(low), "meld_done": True})
                state = replace(state, log=state.log + ({"event": "stockOut", "seat": int(low)},))
        return state
    if move.get("meld"):
        laid: list[str] = []
        for m in move["meld"]:
            laid.extend(m)
        laid_t = tuple(laid)
        zones = state.zones
        zones = zones.put("hand", seat, zones.get("hand", seat).remove_all(laid_t))
        zones = zones.put("meld", seat, zones.get("meld", seat).extend(laid_t))
        state = replace(state, zones=zones)
        state = replace(
            state,
            log=state.log + ({"event": "meld", "seat": seat, "cards": sorted(laid_t)},),
        )
    if move.get("discard"):
        card = str(move["discard"])
        zones = state.zones
        zones = zones.put("discard", None, zones.get("discard", None).add(card))
        zones = zones.put("hand", seat, zones.get("hand", seat).remove_all((card,)))
        state = replace(state, zones=zones)
        state = replace(state, log=state.log + ({"event": "play", "seat": seat, "card": card},))
    hand_after = tuple(state.zones.cards_of("hand", seat))
    # Whole hand melded → go out (RU-3.2 / GIN gin).
    if not hand_after and params.get("goOut", {}).get("when") == "wholeHandMelded":
        state = replace(state, mech={**state.mech, "winner": seat, "meld_kind": "gin"})
        state = replace(state, log=state.log + ({"event": "goOut", "seat": seat},))
        return state
    # Knock (gin): deadwood at most the limit ends the deal.
    knock = params.get("knock", {})
    if move.get("knock") and knock:
        state = replace(state, mech={**state.mech, "winner": seat, "meld_kind": "knock"})
        state = replace(state, log=state.log + ({"event": "knock", "seat": seat},))
        return state
    # Record deadwood for every seat (used by score effects).
    state = _record_deadwood(state, params)
    n = int(state.num_seats)
    state = replace(
        state,
        mech={**state.mech, "meld_turn": (seat + 1) % n, "meld_step": "draw"},
    )
    return state


def meld_done(state: GameState) -> bool:
    params = _params(state)
    if state.mech.get("meld_done") or state.mech.get("meld_kind"):
        return True
    # Stock exhausted ends the deal (RU-3.3 / GIN-3.3 / R5-4.1).
    if params.get("stockExhausted", {}).get("endDeal") and _stock_empty(state, params):
        return True
    return False


handler("melding.turn")(legal_meld_moves)
applier("melding.turn")(apply_meld_move)
