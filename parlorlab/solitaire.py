"""solitaire.turn: shared-column patience (klondike, freecell, spider).

One seat plays against the layout: columns (dealt by the deal phase), a
stock, and per-ruleset extras (waste, free cells). The phase never
completes on its own — the game ends only through the ruleset's
continuous end condition, which the applier checks after every move.

Def call convention: a stack def is called as canStack(covering, moving)
— the card already on the pile first, the card being placed second — so
the defs' algebra (a one rank above b) matches the rule texts ("one rank
lower than the card it covers"). See docs/decisions/0005.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .context import build_ctx, rank_index
from .engine import RulesError, applier, handler
from .state import GameState


def _rank(card: str) -> str:
    return card[:2] if card.startswith("10") else card[0]


def _ctx_of(state: GameState) -> Any:
    _, ctx = build_ctx(state)
    from .trick import _load_defs

    _load_defs(state, ctx)
    return ctx


def _call_def(state: GameState, name: str, *args: Any) -> bool:
    fn = _ctx_of(state).functions.get(name)
    if fn is None:
        raise RulesError(f"ruleset def {name!r} is missing")
    return bool(fn(*args))


def _columns(state: GameState, zone: str) -> int:
    owners = [k[1] for k in state.zones.entries if k[0] == zone and k[1] is not None]
    if owners:
        return max(owners) + 1
    for p in state.ruleset.get("phases", []):
        if p.get("mechanic") != "deal":
            continue
        for pk in p.get("params", {}).get("packets", []):
            if pk.get("to") == zone and "columns" in pk:
                return int(pk["columns"])
    return 0


def _top(state: GameState, zone: str, owner: Any = None) -> str | None:
    cards = state.zones.get(zone, owner).cards
    return cards[-1] if cards else None


def _foundation_owner(state: GameState, seat: int) -> Any:
    return seat if state.zones.scopes.get("foundation") == "seat" else None


def _foundation_ok(
    state: GameState, card: str, seat: int, runs: int = 1, wrap: bool = False
) -> bool:
    """foundationNext: ace-up, exactly the next rank, up to `runs` runs per
    suit (one for the single-deck games, two for the two-deck games like
    Forty Thieves, which build eight foundations).

    One shared foundation zone holds the runs interleaved; a card is legal
    when it is an ace and the suit has fewer than `runs` runs started, or it
    continues one of the suit's incomplete runs (top exactly one rank lower).

    `wrap` (Canfield): the run wraps from king to ace — after a king, an ace
    of the same suit may be played, continuing a new run of that suit.
    """
    zone = state.zones.get("foundation", _foundation_owner(state, seat))
    suit = card[-1]
    seq = [c for c in zone.cards if c[-1] == suit]
    if _rank(card) == "A":
        aces = sum(1 for c in seq if _rank(c) == "A")
        if aces < runs:
            return True
        if wrap and seq and _rank(seq[-1]) == "K":
            # The suit's top run is complete at the king; an ace wraps onto it.
            return True
        return False
    if not seq:
        return False
    # Rebuild the suit's runs in zone order; a run ends when the next card is
    # not its continuation (rank_index is 0-based: A=0 .. K=12). A run is
    # incomplete while its top is below the king (12).
    tops: list[int] = []
    top: int | None = None
    for c in seq:
        r = rank_index("natural", _rank(c))
        if top is None or r == top + 1:
            top = r
        else:
            if top is not None and top < 12:
                tops.append(top)
            top = r
    if top is not None and top < 12:
        tops.append(top)
    if wrap and _rank(card) == "A" and top == 12:
        return True  # an ace wraps onto a completed king run
    return (rank_index("natural", _rank(card)) - 1) in tops


def on_phase_enter(state: GameState) -> GameState:
    """Start the solitaire loop: seat 0, move counter at zero."""
    return replace(state, mech={**state.mech, "sol_turn": 0, "moves": 0})


def _bump_moves(state: GameState) -> GameState:
    """One move: bump the counter in mech (read by _rank_values) and in the
    ruleset's deal-scoped var so `ascending(moves)` ranks reflect real play."""
    n = int(state.mech.get("moves", 0)) + 1
    state = replace(state, mech={**state.mech, "moves": n})
    if "moves" in state.var_scope:
        from .state import with_var

        state = with_var(state, state.var_scope["moves"], "moves", 0, n)
    return state


def _empty_ok(params: dict[str, Any], card: str) -> bool:
    """May `card` lead an empty column? (KL-3.2 king-only, SP any card.)"""
    accepts = str(params.get("emptyColumn", {}).get("accepts", "anyCard"))
    return _rank(card) == "K" if accepts == "kingOrKingRun" else True


def _klondike_moves(state: GameState, params: dict[str, Any]) -> list[dict[str, Any]]:
    seat = 0
    ctx = _ctx_of(state)
    moves: list[dict[str, Any]] = []
    stock = state.zones.get("stock", None)
    waste = state.zones.get("waste", None)
    if stock.cards:
        moves.append({"seat": seat, "call": "draw"})
    else:
        en = params.get("recycle", {}).get("enabled")
        enabled = True if en is None else bool(_eval_int_str(en, ctx))
        if waste.cards and enabled:
            moves.append({"seat": seat, "call": "recycle"})
    wtop = _top(state, "waste")
    cols = _columns(state, "tableau")
    tops = {c: _top(state, "tableau", c) for c in range(cols)}
    for col in range(cols):
        top = tops[col]
        if wtop is not None:
            if top is None:
                if _empty_ok(params, wtop):
                    moves.append(
                        {"seat": seat, "from": "waste", "card": wtop, "to": "tableau", "toCol": col}
                    )
            elif _call_def(state, "canStack", top, wtop):
                moves.append(
                    {"seat": seat, "from": "waste", "card": wtop, "to": "tableau", "toCol": col}
                )
        if top is not None and _foundation_ok(state, top, seat):
            moves.append(
                {"seat": seat, "from": "tableau", "fromCol": col, "card": top, "to": "foundation"}
            )
    if wtop is not None and _foundation_ok(state, wtop, seat):
        moves.append({"seat": seat, "from": "waste", "card": wtop, "to": "foundation"})
    for i in range(cols):
        ti = tops[i]
        if ti is None:
            continue
        for j in range(cols):
            if j == i:
                continue
            tj = tops[j]
            if tj is None:
                if _empty_ok(params, ti):
                    moves.append(
                        {
                            "seat": seat,
                            "from": "tableau",
                            "fromCol": i,
                            "card": ti,
                            "to": "tableau",
                            "toCol": j,
                        }
                    )
            elif _call_def(state, "canStack", tj, ti):
                moves.append(
                    {
                        "seat": seat,
                        "from": "tableau",
                        "fromCol": i,
                        "card": ti,
                        "to": "tableau",
                        "toCol": j,
                    }
                )
    return moves


def _eval_int_str(src: Any, ctx: Any) -> Any:
    from .expr import evaluate_source

    return evaluate_source(str(src), ctx)


def _freecell_moves(state: GameState, params: dict[str, Any]) -> list[dict[str, Any]]:
    seat = 0
    moves: list[dict[str, Any]] = []
    free = state.zones.get("free", None)
    cap = _free_capacity(state)
    cols = _columns(state, "columns")
    tops = {c: _top(state, "columns", c) for c in range(cols)}
    for i in range(cols):
        ti = tops[i]
        if ti is None:
            continue
        if len(free.cards) < cap:
            moves.append({"seat": seat, "from": "columns", "fromCol": i, "card": ti, "to": "free"})
        if _foundation_ok(state, ti, seat):
            moves.append(
                {"seat": seat, "from": "columns", "fromCol": i, "card": ti, "to": "foundation"}
            )
        for j in range(cols):
            if j == i:
                continue
            tj = tops[j]
            if tj is None or _call_def(state, "canStack", tj, ti):
                moves.append(
                    {
                        "seat": seat,
                        "from": "columns",
                        "fromCol": i,
                        "card": ti,
                        "to": "columns",
                        "toCol": j,
                    }
                )
    for card in free.cards:
        if _foundation_ok(state, card, seat):
            moves.append({"seat": seat, "from": "free", "card": card, "to": "foundation"})
        for j in range(cols):
            tj = tops[j]
            if tj is None or _call_def(state, "canStack", tj, card):
                moves.append(
                    {"seat": seat, "from": "free", "card": card, "to": "columns", "toCol": j}
                )
    return moves


def _free_capacity(state: GameState) -> int:
    for z in state.ruleset.get("zones", []):
        if z.get("id") == "free":
            return int(z.get("capacity", 99))
    return 99


def _top_run(state: GameState, col: int) -> list[str]:
    """The longest same-suit descending run ending at the column top.

    Descending build: the top card is the run's lowest rank; each card
    deeper in the stack is exactly one rank higher (SP-2.1).
    """
    cards = state.zones.get("tableau", col).cards
    run: list[str] = []
    for i in range(len(cards) - 1, -1, -1):
        c = cards[i]
        if run:
            prev = run[-1]
            if (
                c[-1] != prev[-1]
                or rank_index("natural", _rank(prev)) != rank_index("natural", _rank(c)) + 1
            ):
                break
        run.append(c)
    run.reverse()  # deepest-first? no: deepest card first, top card last
    return run


def _spider_moves(state: GameState, params: dict[str, Any]) -> list[dict[str, Any]]:
    seat = 0
    moves: list[dict[str, Any]] = []
    cols = _columns(state, "tableau")
    stock = state.zones.get("stock", None)
    if stock.cards and all(len(state.zones.get("tableau", c).cards) > 0 for c in range(cols)):
        moves.append({"seat": seat, "call": "dealRow"})
    runs = {c: _top_run(state, c) for c in range(cols)}
    tops = {c: (runs[c][-1] if runs[c] else None) for c in range(cols)}
    for i in range(cols):
        run = runs[i]
        if not run:
            continue
        head = run[-1]  # the top card leads the moved segment
        # One move per movable segment: the last k cards of the run.
        for k in range(1, len(run) + 1):
            seg = run[-k:]
            for j in range(cols):
                if j == i:
                    continue
                tj = tops[j]
                if tj is None:
                    if _empty_ok(params, head):
                        moves.append(
                            {
                                "seat": seat,
                                "from": "tableau",
                                "fromCol": i,
                                "cards": seg,
                                "to": "tableau",
                                "toCol": j,
                            }
                        )
                elif _call_def(state, "canStack", tj, head):
                    moves.append(
                        {
                            "seat": seat,
                            "from": "tableau",
                            "fromCol": i,
                            "cards": seg,
                            "to": "tableau",
                            "toCol": j,
                        }
                    )
        if len(run) == 13 and _rank(run[0]) == "K":
            moves.append({"seat": seat, "call": "collect", "fromCol": i})
    return moves


def legal_sol_moves(state: GameState, phase: dict[str, Any]) -> list[dict[str, Any]]:
    params = phase.get("params", {})
    style = params.get("style")
    if style == "bakersDozen":
        return _bakers_moves(state, params)
    if style == "fortyThieves":
        return _ft_moves(state, params)
    if style == "yukon":
        return _yukon_moves(state, params)
    if style == "canfield":
        return _canfield_moves(state, params)
    if style == "acesUp":
        return legal_aces_up_moves(state, params)
    if style == "pyramid":
        return _pyramid_moves(state, params)
    if style == "gaps":
        return _gaps_moves(state, params)
    if style == "belleLucie":
        return _belle_lucie_moves(state, params)
    if style == "accordion":
        return _accordion_moves(state, params)
    if "waste" in state.zones.ids:
        return _klondike_moves(state, params)
    if "free" in state.zones.ids:
        return _freecell_moves(state, params)
    return _spider_moves(state, params)


# Accordion geometry: the whole deck in a single line of piles (one card each
# at the deal). A pile moves onto its immediate left neighbour or three piles
# to its left when the top cards share suit or rank (AC-2.1).
_ACCORDION_LINE = 52


def _accordion_can_move(moving: str, target: str) -> bool:
    """AC-2.1: may `moving` be placed on `target`? The top cards share suit
    or rank. `moving` is the card being placed, `target` the card already on
    the pile."""
    return moving[-1] == target[-1] or _rank(moving) == _rank(target)


def _accordion_pile_top(state: GameState, slot: int) -> str | None:
    cards = state.zones.get("tableau", slot).cards
    return cards[-1] if cards else None


def _accordion_moves(state: GameState, params: dict[str, Any]) -> list[dict[str, Any]]:
    """Accordion: a pile moves onto its immediate left neighbour or three
    piles to its left when the top cards share suit or rank (AC-2.1). The
    game is won when all cards compress into one pile (AC-4.1)."""
    seat = 0
    del params
    moves: list[dict[str, Any]] = []
    # A pile at slot i can move left onto i-1 (immediate) or i-3 (three left).
    for i in range(1, _ACCORDION_LINE):
        src = state.zones.get("tableau", i)
        if not src.cards:
            continue  # an empty pile has nothing to move
        card = src.cards[-1]
        for dist in (1, 3):
            j = i - dist
            if j < 0:
                continue
            target = _accordion_pile_top(state, j)
            if target is None:
                continue  # only occupied piles accept (gaps fill by moving left)
            if _accordion_can_move(card, target):
                moves.append(
                    {
                        "seat": seat,
                        "from": "tableau",
                        "fromCol": i,
                        "card": card,
                        "to": "tableau",
                        "toCol": j,
                    }
                )
    return moves


def _accordion_apply(state: GameState, move: dict[str, Any], rng: Any) -> GameState:
    """Apply an accordion move: a pile's top onto a left neighbour."""
    del rng
    seat = int(move.get("seat", 0))
    zones = state.zones
    src = int(move["fromCol"])
    card = str(move["card"])
    dst = int(move["toCol"])
    zones = zones.put("tableau", src, zones.get("tableau", src).remove_all((card,)))
    zones = zones.put("tableau", dst, zones.get("tableau", dst).add(card, True))
    state = replace(
        state,
        zones=zones,
        log=state.log + ({"event": "move", "seat": seat, "card": card, "toCol": dst},),
    )
    state = _bump_moves(state)
    from .engine import _check_end

    return _check_end(state, after_deal=False)


def accordion_done(state: GameState) -> bool:
    """The deal is over when no pile can move (stuck) or all cards are in one
    pile (won, AC-4.1)."""
    piles = sum(1 for i in range(_ACCORDION_LINE) if state.zones.get("tableau", i).cards)
    if piles <= 1:
        return True  # won: everything compressed into one pile
    from .engine import _current_phase

    return not _accordion_moves(state, _current_phase(state))


# La Belle Lucie geometry: seventeen fans of three plus a single (18 fans).
_BELLE_LUCIE_FANS = 18


def _belle_lucie_can_stack(covering: str, moving: str) -> bool:
    """BL-2.1: a card may be placed on a higher card of the SAME suit (the
    fans build down by suit). `covering` is the card already on the fan,
    `moving` the card being placed (the canStack convention: covering,
    moving)."""
    return (
        covering[-1] == moving[-1]
        and rank_index("natural", _rank(covering)) == rank_index("natural", _rank(moving)) + 1
    )


def _belle_lucie_moves(state: GameState, params: dict[str, Any]) -> list[dict[str, Any]]:
    """La Belle Lucie: only the top card of each fan is playable; a fan's top
    moves onto a higher card of the same suit (BL-2.1), or to a foundation
    built up by suit from the ace (BL-2.2); an empty fan is never refilled,
    even with a king (BL-2.3). No stock."""
    seat = 0
    del params
    moves: list[dict[str, Any]] = []
    cols = _columns(state, "tableau")
    tops = {c: _top(state, "tableau", c) for c in range(cols)}
    for i in range(cols):
        ti = tops[i]
        if ti is None:
            continue
        if _foundation_ok(state, ti, seat):
            moves.append(
                {"seat": seat, "from": "tableau", "fromCol": i, "card": ti, "to": "foundation"}
            )
        for j in range(cols):
            if j == i:
                continue
            tj = tops[j]
            if tj is None:
                continue  # BL-2.3: an empty fan is never refilled
            if _belle_lucie_can_stack(tj, ti):
                moves.append(
                    {
                        "seat": seat,
                        "from": "tableau",
                        "fromCol": i,
                        "card": ti,
                        "to": "tableau",
                        "toCol": j,
                    }
                )
    return moves


def _belle_lucie_apply(state: GameState, move: dict[str, Any], rng: Any) -> GameState:
    """Apply a La Belle Lucie move: a fan's top to another fan or a
    foundation."""
    del rng
    seat = int(move.get("seat", 0))
    zones = state.zones
    col = int(move["fromCol"])
    card = str(move["card"])
    zones = zones.put("tableau", col, zones.get("tableau", col).remove_all((card,)))
    if move.get("to") == "foundation":
        zones = zones.put(
            "foundation",
            _foundation_owner(state, seat),
            zones.get("foundation").add(card, True),
        )
    else:
        dst = int(move["toCol"])
        zones = zones.put("tableau", dst, zones.get("tableau", dst).add(card, True))
    state = replace(
        state,
        zones=zones,
        log=state.log + ({"event": "move", "seat": seat, "card": card, "to": str(move["to"])},),
    )
    state = _bump_moves(state)
    from .engine import _check_end

    return _check_end(state, after_deal=False)


def belle_lucie_done(state: GameState) -> bool:
    """The deal is over when no fan's top can be played."""
    from .engine import _current_phase

    return not _belle_lucie_moves(state, _current_phase(state))


# Gaps/Montana geometry: four rows of thirteen, dealt row-major (slot
# r*13 + c). A gap is filled by a card of the same suit and one rank higher
# than the card to its LEFT; a gap right of a king is dead (GA-2.1).
_GAPS_ROWS = 4
_GAPS_PER_ROW = 13


def _gaps_card_at(state: GameState, row: int, col: int) -> str | None:
    """The card at (row, col), or None for a gap / off the row."""
    if col < 0 or col >= _GAPS_PER_ROW:
        return None
    slot = row * _GAPS_PER_ROW + col
    cards = state.zones.get("tableau", slot).cards
    return cards[-1] if cards else None


def _gaps_can_fill(state: GameState, row: int, col: int, card: str) -> bool:
    """GA-2.1: may `card` fill the gap at (row, col)? Same suit and one rank
    higher than the card to the LEFT of the gap; a gap right of a king (or at
    the left edge with no left neighbour) is dead."""
    left = _gaps_card_at(state, row, col - 1)
    if left is None:
        return False
    if _rank(left) == "K":
        return False
    return (
        left[-1] == card[-1]
        and rank_index("natural", _rank(card)) == rank_index("natural", _rank(left)) + 1
    )


def _gaps_moves(state: GameState, params: dict[str, Any]) -> list[dict[str, Any]]:
    """Gaps/Montana: fill each gap with a card of the same suit and one rank
    higher than the card to its left (GA-2.1). The deal is over when no gap
    can be filled."""
    seat = 0
    del params
    moves: list[dict[str, Any]] = []
    for row in range(_GAPS_ROWS):
        for col in range(_GAPS_PER_ROW):
            if _gaps_card_at(state, row, col) is not None:
                continue  # not a gap
            # Candidate cards: any card still in play (the tableau holds every
            # unplayed card; the discard holds the aces, out of play).
            for slot in range(_GAPS_ROWS * _GAPS_PER_ROW):
                cards = state.zones.get("tableau", slot).cards
                if not cards:
                    continue
                card = cards[-1]
                if _gaps_can_fill(state, row, col, card):
                    moves.append(
                        {
                            "seat": seat,
                            "from": "tableau",
                            "fromCol": slot,
                            "card": card,
                            "to": "tableau",
                            "toCol": row * _GAPS_PER_ROW + col,
                        }
                    )
    return moves


def _gaps_apply(state: GameState, move: dict[str, Any], rng: Any) -> GameState:
    """Apply a gaps move: move a card into a gap."""
    del rng
    seat = int(move.get("seat", 0))
    zones = state.zones
    src = int(move["fromCol"])
    card = str(move["card"])
    dst = int(move["toCol"])
    zones = zones.put("tableau", src, zones.get("tableau", src).remove_all((card,)))
    zones = zones.put("tableau", dst, zones.get("tableau", dst).add(card, True))
    state = replace(
        state,
        zones=zones,
        log=state.log + ({"event": "fill", "seat": seat, "card": card},),
    )
    state = _bump_moves(state)
    from .engine import _check_end

    return _check_end(state, after_deal=False)


def gaps_done(state: GameState) -> bool:
    """The deal is over when no gap can be filled."""
    from .engine import _current_phase

    return not _gaps_moves(state, _current_phase(state))


# Pyramid slot geometry: row r holds r+1 cards, row-major from slot 0.
_PYRAMID_ROWS = 7


def _pyramid_slot_row(slot: int) -> int:
    """The row of pyramid slot `slot` (row r starts at slot r*(r+1)//2)."""
    r = 0
    start = 0
    while r < _PYRAMID_ROWS:
        nxt = start + (r + 1)
        if slot < nxt:
            return r
        start = nxt
        r += 1
    return r


def _pyramid_children(slot: int) -> list[int]:
    """The two slots beneath pyramid slot `slot` (the cards that cover it)."""
    r = _pyramid_slot_row(slot)
    c = slot - (r * (r + 1)) // 2
    base = ((r + 1) * (r + 2)) // 2
    return [base + c, base + c + 1]


def _pyramid_uncovered(state: GameState, slot: int) -> bool:
    """PY-2.1: a pyramid card is uncovered when both cards beneath it in the
    next row are gone."""
    if not state.zones.get("tableau", slot).cards:
        return False
    for child in _pyramid_children(slot):
        if state.zones.get("tableau", child).cards:
            return False
    return True


def _pyramid_value(card: str) -> int:
    """PY-2.1 card value: A=1 .. K=13."""
    return rank_index("natural", _rank(card)) + 1


def _pyramid_pair_ok(a: str | None, b: str | None) -> bool:
    """PY-2.1: two cards remove when their values total 13; a lone king
    removes alone."""
    if a is None and b is None:
        return False
    if b is None:
        return a is not None and _rank(a) == "K"
    if a is None:
        return b is not None and _rank(b) == "K"
    return _pyramid_value(a) + _pyramid_value(b) == 13


def _pyramid_moves(state: GameState, params: dict[str, Any]) -> list[dict[str, Any]]:
    """Pyramid: remove pairs of uncovered cards (or a lone king) totalling 13,
    draw the stock to the waste, and match the waste's top with any uncovered
    pyramid card (PY-2.1 to PY-2.3)."""
    seat = 0
    del params
    moves: list[dict[str, Any]] = []
    slots = _PYRAMID_ROWS * (_PYRAMID_ROWS + 1) // 2
    uncovered = [s for s in range(slots) if _pyramid_uncovered(state, s)]
    wtop = _top(state, "waste")
    # Pairs of uncovered pyramid cards totalling 13 (or a lone king).
    for i, a in enumerate(uncovered):
        ca = state.zones.get("tableau", a).cards[-1]
        if _rank(ca) == "K":
            moves.append(
                {"seat": seat, "from": "tableau", "fromCol": a, "card": ca, "to": "foundation"}
            )
            continue
        for b in uncovered[i + 1 :]:
            cb = state.zones.get("tableau", b).cards[-1]
            if _pyramid_pair_ok(ca, cb):
                moves.append(
                    {
                        "seat": seat,
                        "from": "tableau",
                        "fromCol": a,
                        "card": ca,
                        "to": "foundation",
                        "pairFrom": b,
                        "pairCard": cb,
                    }
                )
    # The waste's top pairs with any uncovered pyramid card.
    if wtop is not None:
        for a in uncovered:
            ca = state.zones.get("tableau", a).cards[-1]
            if _pyramid_pair_ok(wtop, ca):
                moves.append(
                    {
                        "seat": seat,
                        "from": "waste",
                        "card": wtop,
                        "to": "foundation",
                        "pairFrom": a,
                        "pairCard": ca,
                    }
                )
    # Draw the stock to the waste (one at a time, passed once).
    stock = state.zones.get("stock", None)
    if stock.cards:
        moves.append({"seat": seat, "call": "draw"})
    return moves


def _pyramid_apply(state: GameState, move: dict[str, Any], rng: Any) -> GameState:
    """Apply a pyramid move: remove a pair (or lone king) to the foundation,
    or draw the stock to the waste."""
    del rng
    seat = int(move.get("seat", 0))
    zones = state.zones
    if move.get("call") == "draw":
        stock = zones.get("stock", None)
        stock_after, taken = stock.take_top(1)
        zones = zones.put("stock", None, stock_after)
        zones = zones.put("waste", None, zones.get("waste", None).add(taken[0], True))
        log = ({"event": "draw", "seat": seat, "card": taken[0]},)
    else:
        # A pair (or lone king) to the foundation. The move carries the
        # pyramid slot in fromCol (tableau source) or comes from the waste.
        card = str(move["card"])
        removed: list[str] = [card]
        if "fromCol" in move:
            col = int(move["fromCol"])
            zones = zones.put("tableau", col, zones.get("tableau", col).remove_all((card,)))
        elif move.get("from") == "waste":
            waste = zones.get("waste", None)
            zones = zones.put("waste", None, waste.remove_all((card,)))
        if "pairFrom" in move:
            pcol = int(move["pairFrom"])
            pcard = str(move["pairCard"])
            zones = zones.put("tableau", pcol, zones.get("tableau", pcol).remove_all((pcard,)))
            removed.append(pcard)
        zones = zones.put(
            "foundation",
            _foundation_owner(state, seat),
            zones.get("foundation").extend(tuple(removed), True),
        )
        log = ({"event": "match", "seat": seat, "cards": removed},)
    state = replace(state, zones=zones, log=state.log + log)
    state = _bump_moves(state)
    from .engine import _check_end

    return _check_end(state, after_deal=False)


def pyramid_done(state: GameState) -> bool:
    """The deal is over when no pair can be removed and the stock is empty."""
    from .engine import _current_phase

    return not _pyramid_moves(state, _current_phase(state))


def _aces_up_rank(card: str) -> int:
    """Aces Up ranks aces high (AU-2.1): A=13, K=12, ... 2=1."""
    r = _rank(card)
    if r == "A":
        return 13
    return rank_index("natural", r) + 1  # natural A=0..K=12 -> 1..13 minus ace


def _aces_up_discards(state: GameState) -> list[str]:
    """AU-2.1: when two or more pile tops share a suit, all but the
    highest-ranked are discarded (aces rank high). Returns the cards to
    discard from the current tops."""
    cols = _columns(state, "tableau")
    tops = {c: _top(state, "tableau", c) for c in range(cols)}
    by_suit: dict[str, list[tuple[int, str]]] = {}
    for top in tops.values():
        if top is None:
            continue
        by_suit.setdefault(top[-1], []).append((_aces_up_rank(top), top))
    discard: list[str] = []
    for cards in by_suit.values():
        if len(cards) < 2:
            continue
        cards.sort(key=lambda ct: ct[0])
        # Keep the highest; discard the rest.
        discard.extend(card for _rank_idx, card in cards[:-1])
    return discard


def _aces_up_can_fill(state: GameState) -> bool:
    """AU-3.1: any empty pile may be filled from another pile's top."""
    cols = _columns(state, "tableau")
    empties = any(not state.zones.get("tableau", c).cards for c in range(cols))
    filled = any(state.zones.get("tableau", c).cards for c in range(cols))
    return empties and filled


def _aces_up_fill_progress(state: GameState, from_col: int, card: str, to_col: int) -> bool:
    """AU-3.1 makes progress only when a fill enables a discard: moving `card`
    into empty pile `to_col` must create a same-suit pair among the tops (so
    the next discard pass removes a card). Without this the fill is a pointless
    shuffle between piles and the deal never terminates."""
    cols = _columns(state, "tableau")
    tops: dict[int, str | None] = {}
    for c in range(cols):
        zone = state.zones.get("tableau", c)
        if c == from_col:
            # The moved card leaves its pile; the next card down becomes top.
            rest = zone.cards[:-1]
            tops[c] = rest[-1] if rest else None
        else:
            tops[c] = zone.cards[-1] if zone.cards else None
    tops[to_col] = card  # the fill lands here
    by_suit: dict[str, int] = {}
    for top in tops.values():
        if top is not None:
            by_suit[top[-1]] = by_suit.get(top[-1], 0) + 1
    return any(n >= 2 for n in by_suit.values())


def legal_aces_up_moves(state: GameState, phase: dict[str, Any]) -> list[dict[str, Any]]:
    """Aces Up: discard same-suit lower tops, fill empty piles from other
    tops (only when the fill enables a discard), and deal the next four cards
    when no other move remains (AU-2.1 to AU-4.1)."""
    seat = 0
    params = phase.get("params", {})
    del params
    moves: list[dict[str, Any]] = []
    # Discard same-suit lower tops (AU-2.1).
    for card in _aces_up_discards(state):
        moves.append({"seat": seat, "call": "discard", "card": card})
    # Fill an empty pile from another pile's top, only when it progresses
    # (AU-3.1): the moved card must create a same-suit pair among the tops.
    if _aces_up_can_fill(state):
        cols = _columns(state, "tableau")
        for i in range(cols):
            if state.zones.get("tableau", i).cards:
                continue
            for j in range(cols):
                if j == i:
                    continue
                top = _top(state, "tableau", j)
                if top is not None and _aces_up_fill_progress(state, j, top, i):
                    moves.append(
                        {
                            "seat": seat,
                            "from": "tableau",
                            "fromCol": j,
                            "card": top,
                            "to": "tableau",
                            "toCol": i,
                        }
                    )
    if moves:
        return moves
    # No discards, no fills: deal the next four cards (AU-4.1).
    stock = state.zones.get("stock", None)
    if stock.cards:
        moves.append({"seat": seat, "call": "deal"})
    return moves


def apply_aces_up_move(state: GameState, move: dict[str, Any], rng: Any) -> GameState:
    del rng  # Aces Up is deterministic
    seat = int(move.get("seat", 0))
    zones = state.zones
    call = move.get("call")
    if call == "discard":
        card = str(move["card"])
        # The card is a pile top; remove it from its column.
        for c in range(_columns(state, "tableau")):
            zone = zones.get("tableau", c)
            if zone.cards and zone.cards[-1] == card:
                zones = zones.put("tableau", c, zone.remove_all((card,)))
                break
        zones = zones.put("discard", None, zones.get("discard", None).add(card, True))
        log = ({"event": "discard", "seat": seat, "card": card},)
    elif call == "deal":
        # Deal the next four cards onto the four piles (AU-4.1).
        cols = _columns(state, "tableau")
        for c in range(cols):
            stock = zones.get("stock", None)
            if not stock.cards:
                break
            zones = zones.put("stock", None, type(stock)(cards=stock.cards[:-1], faces=()))
            zones = zones.put("tableau", c, zones.get("tableau", c).add(stock.cards[-1], True))
        log = ({"event": "deal", "seat": seat},)
    else:
        col = int(move["fromCol"])
        card = str(move["card"])
        zones = zones.put("tableau", col, zones.get("tableau", col).remove_all((card,)))
        zones = zones.put(
            "tableau",
            int(move["toCol"]),
            zones.get("tableau", int(move["toCol"])).add(card, True),
        )
        log = ({"event": "move", "seat": seat, "card": card, "toCol": int(move["toCol"])},)
    state = replace(state, zones=zones, log=state.log + log)
    state = _bump_moves(state)
    from .engine import _check_end

    return _check_end(state, after_deal=False)


def aces_up_done(state: GameState) -> bool:
    """The deal is over when no discards, fills or deals remain: the stock is
    empty and no same-suit pair or empty pile can be acted on."""
    from .engine import _current_phase

    return not legal_aces_up_moves(state, _current_phase(state))


def _canfield_moves(state: GameState, params: dict[str, Any]) -> list[dict[str, Any]]:
    """Canfield: the tableau packs down in alternating colour (turning the
    corner ace-to-king); cards move individually or as a sequence; the four
    foundations build up in suit wrapping king-to-ace; the stock is dealt in
    packets of three to the waste; the reserve's top card is used whenever
    possible (CN-2.4)."""
    seat = 0
    wrap = bool(params.get("foundationWrap", False))
    stock = state.zones.get("stock", None)
    moves: list[dict[str, Any]] = []
    if stock.cards:
        moves.append({"seat": seat, "call": "draw"})
    wtop = _top(state, "waste")
    rtop = _top(state, "reserve")
    cols = _columns(state, "tableau")
    tops = {c: _top(state, "tableau", c) for c in range(cols)}
    # The reserve's top is playable to a foundation or a tableau gap whenever
    # possible (CN-2.4); it takes precedence over the waste in the move list.
    for src, card in (("reserve", rtop), ("waste", wtop)):
        if card is None:
            continue
        for col in range(cols):
            top = tops[col]
            if top is None or _call_def(state, "canStack", top, card):
                moves.append(
                    {"seat": seat, "from": src, "card": card, "to": "tableau", "toCol": col}
                )
        if _foundation_ok(state, card, seat, wrap=wrap):
            moves.append({"seat": seat, "from": src, "card": card, "to": "foundation"})
    for col in range(cols):
        top = tops[col]
        if top is not None and _foundation_ok(state, top, seat, wrap=wrap):
            moves.append(
                {"seat": seat, "from": "tableau", "fromCol": col, "card": top, "to": "foundation"}
            )
    # Tableau-to-tableau: a card or a sequence onto a higher alternating-colour
    # card, or into an empty column (CN-2.1).
    for i in range(cols):
        ti = tops[i]
        if ti is None:
            continue
        for j in range(cols):
            if j == i:
                continue
            tj = tops[j]
            if tj is None:
                moves.append(
                    {
                        "seat": seat,
                        "from": "tableau",
                        "fromCol": i,
                        "card": ti,
                        "to": "tableau",
                        "toCol": j,
                    }
                )
            elif _call_def(state, "canStack", tj, ti):
                moves.append(
                    {
                        "seat": seat,
                        "from": "tableau",
                        "fromCol": i,
                        "card": ti,
                        "to": "tableau",
                        "toCol": j,
                    }
                )
    return moves


def _yukon_tail(cards: list[str], face_up_from: int) -> list[str]:
    """YK-2.1: the face-up tail of a column — every card from the first face-
    up card to the top. The cards below need not be in any order; the whole
    tail moves together. `face_up_from` is the index of the first face-up
    card (the deal's faceUpCount marks it)."""
    return cards[face_up_from:]


def _yukon_can_land(moving: str, target: str) -> bool:
    """YK-2.1: the moving card lands on a target one rank higher and of the
    opposite colour. `moving` is the card being placed, `target` the card
    already on the pile."""
    return rank_index("natural", _rank(moving)) == rank_index(
        "natural", _rank(target)
    ) + 1 and _is_red(moving) != _is_red(target)


def _is_red(card: str) -> bool:
    return card[-1] in ("H", "D")


def _yukon_moves(state: GameState, params: dict[str, Any]) -> list[dict[str, Any]]:
    """Yukon: no stock. Any face-up card moves with the cards on top of it
    (the tail below the landing card need not be ordered); the landing card
    must be a descending alternate-colour sequence on the target, or lead an
    empty column as a king (YK-3.1). Foundations build up by suit."""
    seat = 0
    cols = _columns(state, "tableau")
    moves: list[dict[str, Any]] = []
    columns = [list(state.zones.get("tableau", c).cards) for c in range(cols)]
    faces = [list(state.zones.get("tableau", c).faces) for c in range(cols)]
    for i in range(cols):
        col, face = columns[i], faces[i]
        if not col:
            continue
        # The first face-up card is the lowest movable card of the column.
        up_from = next((k for k in range(len(col)) if face[k]), len(col))
        for k in range(up_from, len(col)):
            head = col[k]  # the card that lands
            tail = col[k:]  # it and everything on top of it
            if _foundation_ok(state, head, seat) and k == len(col) - 1:
                # Only the column's top card can go to a foundation.
                moves.append(
                    {
                        "seat": seat,
                        "from": "tableau",
                        "fromCol": i,
                        "cards": [head],
                        "to": "foundation",
                    }
                )
            for j in range(cols):
                if j == i:
                    continue
                target = columns[j][-1] if columns[j] else None
                if target is None:
                    if _rank(head) == "K" and k == up_from:
                        # YK-3.1: an empty column takes a king-led tail.
                        moves.append(
                            {
                                "seat": seat,
                                "from": "tableau",
                                "fromCol": i,
                                "cards": tail,
                                "to": "tableau",
                                "toCol": j,
                            }
                        )
                elif _yukon_can_land(head, target):
                    moves.append(
                        {
                            "seat": seat,
                            "from": "tableau",
                            "fromCol": i,
                            "cards": tail,
                            "to": "tableau",
                            "toCol": j,
                        }
                    )
    return moves


def _ft_can_stack(covering: str, moving: str) -> bool:
    """FT-2.1: a card may be placed on a lower card of the SAME suit, one card
    at a time. `covering` is the card already on the pile, `moving` the card
    being placed (the canStack convention: covering, moving)."""
    return (
        covering[-1] == moving[-1]
        and rank_index("natural", _rank(covering)) == rank_index("natural", _rank(moving)) + 1
    )


def _ft_moves(state: GameState, params: dict[str, Any]) -> list[dict[str, Any]]:
    """Forty Thieves: single-card moves onto a lower card of the same suit,
    onto the foundations (two runs per suit), and any card into an empty
    column (FT-3.2). The stock is drawn one at a time and passed once (no
    recycle); the waste's top is playable."""
    seat = 0
    runs = int(params.get("foundationRuns", 1))
    stock = state.zones.get("stock", None)
    if stock.cards:
        moves: list[dict[str, Any]] = [{"seat": seat, "call": "draw"}]
    else:
        moves = []
    wtop = _top(state, "waste")
    cols = _columns(state, "tableau")
    tops = {c: _top(state, "tableau", c) for c in range(cols)}
    for col in range(cols):
        top = tops[col]
        if wtop is not None:
            if top is None or _ft_can_stack(top, wtop):
                moves.append(
                    {"seat": seat, "from": "waste", "card": wtop, "to": "tableau", "toCol": col}
                )
        if top is not None and _foundation_ok(state, top, seat, runs):
            moves.append(
                {"seat": seat, "from": "tableau", "fromCol": col, "card": top, "to": "foundation"}
            )
    if wtop is not None and _foundation_ok(state, wtop, seat, runs):
        moves.append({"seat": seat, "from": "waste", "card": wtop, "to": "foundation"})
    for i in range(cols):
        ti = tops[i]
        if ti is None:
            continue
        for j in range(cols):
            if j == i:
                continue
            tj = tops[j]
            if tj is None:
                moves.append(
                    {
                        "seat": seat,
                        "from": "tableau",
                        "fromCol": i,
                        "card": ti,
                        "to": "tableau",
                        "toCol": j,
                    }
                )
            elif _ft_can_stack(tj, ti):
                moves.append(
                    {
                        "seat": seat,
                        "from": "tableau",
                        "fromCol": i,
                        "card": ti,
                        "to": "tableau",
                        "toCol": j,
                    }
                )
    return moves


def _bakers_can_stack(covering: str, moving: str) -> bool:
    """BD-2.1: a card may be placed on a higher rank regardless of suit, one
    card at a time. `covering` is the card already on the pile, `moving` the
    card being placed (the canStack convention: covering, moving)."""
    return rank_index("natural", _rank(covering)) == rank_index("natural", _rank(moving)) + 1


def _bakers_moves(state: GameState, params: dict[str, Any]) -> list[dict[str, Any]]:
    """Baker's Dozen: single-card moves onto a higher rank (any suit), onto
    the foundations, and never into an empty column (BD-3.1). No stock."""
    seat = 0
    cols = _columns(state, "tableau")
    tops = {c: _top(state, "tableau", c) for c in range(cols)}
    moves: list[dict[str, Any]] = []
    for i in range(cols):
        ti = tops[i]
        if ti is None:
            continue
        if _foundation_ok(state, ti, seat):
            moves.append(
                {"seat": seat, "from": "tableau", "fromCol": i, "card": ti, "to": "foundation"}
            )
        for j in range(cols):
            if j == i:
                continue
            tj = tops[j]
            if tj is None:
                continue  # BD-3.1: an emptied column is never refilled
            if _bakers_can_stack(tj, ti):
                moves.append(
                    {
                        "seat": seat,
                        "from": "tableau",
                        "fromCol": i,
                        "card": ti,
                        "to": "tableau",
                        "toCol": j,
                    }
                )
    return moves


def apply_sol_move(state: GameState, move: dict[str, Any], rng: Any) -> GameState:
    from .engine import _current_phase

    style = _current_phase(state).get("params", {}).get("style")
    if style == "acesUp":
        return apply_aces_up_move(state, move, rng)
    if style == "pyramid":
        return _pyramid_apply(state, move, rng)
    if style == "gaps":
        return _gaps_apply(state, move, rng)
    if style == "belleLucie":
        return _belle_lucie_apply(state, move, rng)
    if style == "accordion":
        return _accordion_apply(state, move, rng)
    del rng  # solitaire moves are deterministic
    seat = int(move.get("seat", 0))
    zones = state.zones
    log: tuple[dict[str, Any], ...] = ()
    if move.get("call") == "draw":
        params = _current_params(state)
        ctx = _ctx_of(state)
        count = int(_eval_int_str(params["draw"].get("count", "1"), ctx))
        taken: list[str] = []
        stock = zones.get("stock", None)
        for _ in range(count):
            if not stock.cards:
                break
            taken.append(stock.cards[-1])
            stock = type(stock)(cards=stock.cards[:-1], faces=stock.faces[:-1])
        zones = zones.put("stock", None, stock)
        zones = zones.put("waste", None, zones.get("waste", None).extend(tuple(taken), True))
        log = ({"event": "draw", "seat": seat, "count": len(taken)},)
    elif move.get("call") == "recycle":
        waste = zones.get("waste", None)
        order = list(waste.cards)
        order.reverse()
        zones = zones.put(
            "stock", None, zones.get("stock", None).extend(tuple(order), face_up=False)
        )
        zones = zones.put("waste", None, type(waste)(cards=(), faces=()))
        log = ({"event": "recycle", "seat": seat, "count": len(order)},)
    elif move.get("call") == "dealRow":
        cols = _columns(state, "tableau")
        for c in range(cols):
            stock = zones.get("stock", None)
            if not stock.cards:
                break
            zones = zones.put("stock", None, type(stock)(cards=stock.cards[:-1], faces=()))
            zones = zones.put("tableau", c, zones.get("tableau", c).add(stock.cards[-1], True))
        log = ({"event": "dealRow", "seat": seat},)
    elif move.get("call") == "collect":
        col = int(move["fromCol"])
        run = _top_run(state, col)
        zone = zones.get("tableau", col)
        zones = zones.put("tableau", col, zone.remove_all(tuple(run)))
        zones = zones.put(
            "foundation",
            _foundation_owner(state, seat),
            zones.get("foundation").extend(tuple(run), True),
        )
        log = ({"event": "collect", "seat": seat, "cards": len(run)},)
    else:
        cards = tuple(move["cards"]) if "cards" in move else (str(move["card"]),)
        src_owner = int(move["fromCol"]) if move.get("from") in ("tableau", "columns") else None
        dst_owner: Any = None
        if move.get("to") in ("tableau", "columns"):
            dst_owner = int(move["toCol"])
        elif _foundation_owner(state, seat) is not None and move.get("to") == "foundation":
            dst_owner = seat
        src = zones.get(str(move["from"]), src_owner)
        zones = zones.put(str(move["from"]), src_owner, src.remove_all(cards))
        # Removing a run's tail exposes the card beneath it: flip it up
        # (KL-3.1 / SP-2.1). Only in column zones; nothing hides underneath
        # the waste or a free cell.
        src_zone = zones.get(str(move["from"]), src_owner)
        if src_zone.cards and move.get("from") in ("tableau", "columns"):
            zones = zones.put(
                str(move["from"]),
                src_owner,
                src_zone.with_face(src_zone.cards[-1], True),
            )
        zones = zones.put(
            str(move["to"]), dst_owner, zones.get(str(move["to"]), dst_owner).extend(cards, True)
        )
        log = ({"event": "move", "seat": seat, "cards": list(cards), "to": str(move["to"])},)
    state = replace(state, zones=zones, log=state.log + log)
    state = _bump_moves(state)
    from .engine import _check_end

    return _check_end(state, after_deal=False)


def _current_params(state: GameState) -> dict[str, Any]:
    from .engine import _current_phase

    params: dict[str, Any] = _current_phase(state).get("params", {})
    return params


def sol_done(state: GameState) -> bool:
    """The phase ends when the continuous end condition fires (checked in
    apply_sol_move via _check_end) or when no legal move is left: a stuck
    patience game is over as a loss, so the turn loop cannot spin."""
    from .engine import _current_phase

    phase = _current_phase(state)
    if phase.get("params", {}).get("style") == "acesUp":
        return aces_up_done(state)
    if phase.get("params", {}).get("style") == "pyramid":
        return pyramid_done(state)
    if phase.get("params", {}).get("style") == "gaps":
        return gaps_done(state)
    if phase.get("params", {}).get("style") == "belleLucie":
        return belle_lucie_done(state)
    if phase.get("params", {}).get("style") == "accordion":
        return accordion_done(state)
    return not legal_sol_moves(state, phase)


handler("solitaire.turn")(legal_sol_moves)
applier("solitaire.turn")(apply_sol_move)


# ---------------------------------------------------------------- golf (GO)

# Golf (patience, a.k.a. One Foundation) is not the klondike family: it has
# no per-suit foundations and no waste-to-play loop. One pile is built by
# rank alone — a card joins it when its rank is exactly one above or below
# the pile's top, any suit, no wrap (an ace never sits on a king). The
# tableau is seven columns of five, all face up; the stock is turned onto
# the pile one card at a time only when no column top can be played. The
# deal is over when the stock is empty and no column top can be played.
# Sources: the game's Wikipedia article and the books it cites (Parlett,
# Bathe, Morehead, Cornelius); Pagat has no per-game page for it.


def _golf_pile_ok(state: GameState, card: str) -> bool:
    """May `card` join the pile? One rank above or below the top, any
    suit, no wrap (natural order A low .. K high, so A pairs only with 2
    and K only with Q), and nothing at all on a king: the king closes the
    pile (Wikipedia's Golf, citing Parlett and Bathe)."""
    pile = state.zones.get("waste", None).cards
    if not pile:
        return False
    top = pile[-1]
    if _rank(top) == "K":
        return False
    return abs(rank_index("natural", _rank(card)) - rank_index("natural", _rank(top))) == 1


def legal_golf_moves(state: GameState, phase: dict[str, Any]) -> list[dict[str, Any]]:
    """Golf: play column tops onto the pile; turn the stock only when no
    column top can be played (GO-2.1, GO-2.2)."""
    seat = 0
    params = phase.get("params", {})
    del params  # the pile rule is fixed by the mechanic, not by params
    moves: list[dict[str, Any]] = []
    cols = _columns(state, "tableau")
    for col in range(cols):
        top = _top(state, "tableau", col)
        if top is not None and _golf_pile_ok(state, top):
            moves.append(
                {"seat": seat, "from": "tableau", "fromCol": col, "card": top, "to": "waste"}
            )
    if not moves:
        stock = state.zones.get("stock", None)
        if stock.cards:
            moves.append({"seat": seat, "call": "turn"})
    return moves


def apply_golf_move(state: GameState, move: dict[str, Any], rng: Any) -> GameState:
    del rng  # golf is deterministic
    seat = int(move.get("seat", 0))
    zones = state.zones
    if move.get("call") == "turn":
        stock = zones.get("stock", None)
        stock_after, taken = stock.take_top(1)
        zones = zones.put("stock", None, stock_after)
        zones = zones.put("waste", None, zones.get("waste", None).add(taken[0], True))
        log = ({"event": "turn", "seat": seat, "card": taken[0]},)
    else:
        col = int(move["fromCol"])
        card = str(move["card"])
        zones = zones.put("tableau", col, zones.get("tableau", col).remove_all((card,)))
        zones = zones.put("waste", None, zones.get("waste", None).add(card, True))
        log = ({"event": "move", "seat": seat, "card": card, "to": "waste"},)
    state = replace(state, zones=zones, log=state.log + log)
    state = _bump_moves(state)
    from .engine import _check_end

    return _check_end(state, after_deal=False)


def golf_done(state: GameState) -> bool:
    """The deal is over when no column top can be played and the stock is
    empty: nothing else is ever legal, so the turn loop cannot spin."""
    from .engine import _current_phase

    return not legal_golf_moves(state, _current_phase(state))


handler("solitaire.golf")(legal_golf_moves)
applier("solitaire.golf")(apply_golf_move)
