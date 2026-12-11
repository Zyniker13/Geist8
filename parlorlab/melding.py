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
    # Jokers (proposal 0001): id "JokerN", rank the literal "Joker", no suit.
    if card.startswith("Joker"):
        return "Joker"
    if card == "Fool":
        return "Fool"
    if card.startswith("Trump"):
        return "T" + card[len("Trump") :]
    return card[:2] if card.startswith("10") else card[0]


def _suit(card: str) -> str:
    if card.startswith("Joker"):
        return ""
    if card == "Fool":
        return ""
    if card.startswith("Trump"):
        return ""
    return card[-1]


def _has_run(cards: tuple[str, ...], length: int) -> bool:
    """True when `cards` hold `length` consecutive same-suit ranks (Chinchón).

    The run order is RANKS (aces low, no king-ace wrap), the same ladder the
    meld detector uses, so a chinchón is exactly a run of `length` in a suit.
    """
    by_suit: dict[str, set[int]] = {}
    for c in cards:
        r = _rank(c)
        if r not in RANKS:
            continue
        by_suit.setdefault(_suit(c), set()).add(RANKS.index(r))
    for suit_positions in by_suit.values():
        positions: list[int] = sorted(suit_positions)
        run = 1
        for i in range(1, len(positions)):
            run = run + 1 if positions[i] == positions[i - 1] + 1 else 1
            if run >= length:
                return True
    return False


def _wild_cards(state: GameState) -> frozenset[str]:
    """The ruleset's wild ids: jokers (deck.jokers, proposal 0001) plus any
    ordinary ids named in deck.wilds (Canasta's red threes)."""
    deck = state.ruleset.get("deck", {}) if isinstance(state.ruleset, dict) else {}
    wilds: set[str] = set(deck.get("wilds", []) or [])
    wilds.update(f"Joker{i}" for i in range(1, int(deck.get("jokers", 0) or 0) + 1))
    return frozenset(wilds)


_CARD_VALUE_CACHE: dict[tuple[str, Any], dict[str, int]] = {}


def _card_value(state: GameState, card: str) -> int:
    """The ruleset's cardValue def, or the standard rummy values.

    Cached per ruleset and wildsWorth: the def is a pure function of the
    card, and the wild premium only varies with wildsWorth.
    """
    rid = state.ruleset_id
    worth = state.mech.get("wilds_worth")
    cache = _CARD_VALUE_CACHE.setdefault((rid, worth), {})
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
    # A wild's melded value (proposal 0001): wildsWorth from the melding
    # phase params, else the card's ordinary value.
    if worth is not None and card in _wild_cards(state):
        value = int(worth)
    cache[card] = value
    return value


def _default_value(card: str) -> int:
    r = _rank(card)
    if r == "Joker":
        return 0  # without wildsWorth, a wild is worth the card it stands for
    if r in ("J", "Q", "K"):
        return 10
    if r == "A":
        return 1
    return RANKS.index(r) + 1


def all_melds(
    cards: tuple[str, ...],
    kinds: set[str],
    wilds: frozenset[str] = frozenset(),
) -> list[tuple[str, ...]]:
    """Every maximal meld in `cards` (sets and/or runs).

    Wilds (proposal 0001: jokers and deck.wilds ids) substitute for any
    missing card of a set or run. Every wild may stand for at most one
    card per meld, and a meld must hold at least one natural card.
    """
    melds: list[tuple[str, ...]] = []
    if "set" in kinds:
        # A wild stands for the next copy of any rank that already has a
        # natural representative. The meld lists the natural ids plus the
        # wild's own ids — never a fabricated duplicate of a natural id —
        # and must reach three or more cards with at least one natural.
        by_rank: Counter[str] = Counter(_rank(c) for c in cards if c not in wilds)
        wild = [c for c in cards if c in wilds]
        for r, n in by_rank.items():
            if r == "Joker":
                continue  # jokers stand for other cards; never rank "Joker"
            if n >= 3:
                melds.append(tuple(sorted(c for c in cards if _rank(c) == r and c not in wilds)))
            for k in range(1, len(wild) + 1):
                if n + k >= 3 and k <= len(wild):
                    base = sorted(c for c in cards if _rank(c) == r and c not in wilds)
                    melds.append(tuple(base + wild[:k]))
    if "run" in kinds:
        by_suit: dict[str, list[str]] = {}
        for c in cards:
            if c in wilds:
                continue
            by_suit.setdefault(_suit(c), []).append(_rank(c))
        wild = [c for c in cards if c in wilds]
        for suit, ranks in by_suit.items():
            seq = sorted((r for r in RANKS if r in ranks), key=RANKS.index)
            # Every maximal natural segment; each can absorb wilds to
            # bridge gaps or extend either end, within the wild budget.
            for start in range(len(seq)):
                for end in range(start + 1, len(seq) + 1):
                    seg = seq[start:end]
                    if len(seg) + len(wild) < 3:
                        continue
                    lo = RANKS.index(seg[0])
                    hi = RANKS.index(seg[-1])
                    gaps = hi - lo + 1 - len(seg)
                    if gaps > len(wild):
                        continue
                    span: list[str] = []
                    wi = 0
                    for i in range(lo, hi + 1):
                        r = RANKS[i]
                        if r in seg:
                            span.append(f"{r}{suit}")
                        elif wi < len(wild):
                            span.append(wild[wi])
                            wi += 1
                    if len(span) >= 3:
                        melds.append(tuple(span))
    return melds


def best_melds(
    state: GameState,
    cards: tuple[str, ...],
    kinds: set[str],
    wilds: frozenset[str] = frozenset(),
) -> tuple[tuple[tuple[str, ...], ...], int]:
    """Greedy disjoint meld cover maximizing melded value; returns (melds, deadwood).

    A wild that appears in a meld is worth the ruleset's wildsWorth value
    (Hand and Foot: 50) or the value of the card it stands for when no
    wildsWorth is given.
    """
    ranked = sorted(
        all_melds(cards, kinds, wilds),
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
    worth = params.get("wildsWorth")
    mech = {**state.mech, "meld_turn": first, "meld_step": "draw"}
    if worth is not None:
        mech["wilds_worth"] = int(worth)
    return replace(state, mech=mech)


def _stock_empty(state: GameState, params: dict[str, Any]) -> bool:
    stock_from = str(params.get("draw", {}).get("from", "stock"))
    return not state.zones.cards_of(stock_from, None)


def legal_meld_moves(state: GameState, _phase: dict[str, Any]) -> list[dict[str, Any]]:
    params = _params(state)
    seat = _turn_owner(state)
    hand = tuple(state.zones.cards_of("hand", seat))
    kinds = set(params.get("melds", []))
    wilds = _wild_cards(state)
    if state.mech.get("meld_step") == "draw":
        moves: list[dict[str, Any]] = []
        draw = params.get("draw", {})
        if draw.get("orDiscard") and state.zones.cards_of(str(draw["orDiscard"]), None):
            top = state.zones.cards_of(str(draw["orDiscard"]), None)[-1]
            # Take the discard when it completes a meld with the hand
            # (deterministic and legal for the naive policy).
            trial = tuple(sorted(hand + (top,)))
            wilds = _wild_cards(state)
            if all_melds(trial, kinds, wilds) and not all_melds(hand, kinds, wilds):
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
    melds, deadwood = best_melds(state, hand, kinds, wilds)
    moves = []
    if melds:
        moves.append({"seat": seat, "meld": [list(m) for m in melds]})
    elif hand:
        hi = max(hand, key=lambda c: (_card_value(state, c), c))
        moves.append({"seat": seat, "discard": hi})
    knock = params.get("knock", {})
    if knock and hand:
        laid = tuple(state.mech.get("meld_last", []))
        _, dw_after = best_melds(state, tuple(sorted(set(hand) - set(laid))), kinds, wilds)
        limit_src = knock.get("maxDeadwood", 0)
        if isinstance(limit_src, str) and limit_src.startswith("options."):
            limit = int(state.options.get(limit_src.split(".", 1)[1], 0))
        else:
            limit = int(limit_src)
        if limit and dw_after <= limit:
            moves.append({"seat": seat, "knock": True})
    return moves or [{"seat": seat, "call": "pass"}]


def _record_deadwood(state: GameState, params: dict[str, Any]) -> GameState:
    """Refresh every seat's deadwood and melded-value vars from the meld cover.

    deadwood is the value of the hand the cover leaves behind; melded is the
    value of the cards already on the seat's meld zone (melded wilds price at
    wildsWorth). Score effects read both as deal.deadwood[s] / deal.melded[s].
    """
    kinds = set(params.get("melds", []))
    wilds = _wild_cards(state)
    table: dict[int, int] = {}
    melded: dict[int, int] = {}
    for s in range(state.num_seats):
        h = tuple(state.zones.cards_of("hand", s))
        _, dw = best_melds(state, h, kinds, wilds)
        table[s] = dw
        melded[s] = sum(_card_value(state, c) for c in state.zones.cards_of("meld", s))
    return replace(
        state,
        vars={
            **state.vars,
            "seat": {
                **state.vars["seat"],
                "deadwood": table,
                "melded": melded,
            },
        },
    )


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
    # Chinchón (decision 0053): a run of N consecutive same-suit cards in the
    # seat's meld zone wins the game (the chinchón). goOut.when: "runOf" with
    # goOut.run: N.
    go_out = params.get("goOut", {})
    if go_out.get("when") == "runOf":
        run_len = int(go_out.get("run", 7))
        melded = tuple(state.zones.cards_of("meld", seat))
        if _has_run(melded, run_len):
            state = replace(state, mech={**state.mech, "winner": seat, "meld_kind": "chinchon"})
            entry = {"event": "goOut", "seat": seat, "kind": "chinchon"}
            state = replace(state, log=state.log + (entry,))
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
