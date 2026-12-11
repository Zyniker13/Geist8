"""Deal mechanic: packets, turnOver, first-dealer selection, round-robin order."""

from __future__ import annotations

import random
from collections.abc import Mapping
from dataclasses import replace
from typing import Any

from .state import Card, GameState, Seat, Zone, Zones, deck_cards


def shuffle_fresh_deck(state: GameState, rng: random.Random) -> GameState:
    """Put the full deck, face down, into the deal source zone ('stock' by default).

    Called at the start of each deal cycle; the deck order comes from rng.
    """
    doc = state.ruleset
    source = "stock"
    for p in doc["phases"]:
        if p.get("mechanic") == "deal":
            source = p.get("params", {}).get("source", "stock")
            break
    cards = tuple(deck_cards(doc["deck"]))
    order = list(cards)
    rng.shuffle(order)
    zones = state.zones
    # A new deal cycle resets the table: every zone instance other than the
    # deal source starts empty (played/taken/discards are gathered back into
    # the deck). Iterate the actual entries so seat-scoped zones, columned
    # zones (owner = column index) and undeclared ids (a deal source the
    # ruleset does not declare, e.g. freecell's stock) all reset.
    for zid, owner in list(zones.entries):
        if zid == source:
            continue
        if zones.entries[(zid, owner)].cards:
            zones = zones.put(zid, owner, Zone((), ()))
    zones = zones.put(source, None, Zone(tuple(order), (False,) * len(order)))
    return replace(state, zones=zones)


def first_dealer(
    doc: Mapping[str, Any], state: GameState, rng: random.Random
) -> tuple[GameState, Seat]:
    """Resolve setup.firstDealer. Needs a dealt stock for cut-based methods."""
    how = doc.get("setup", {}).get("firstDealer", "first")
    n = state.num_seats
    dealer: int
    if how in ("first", "randomCut"):
        dealer = rng.randrange(n)
    elif how in ("highCut", "lowCut", "firstJack"):
        # One card round the table, face up; high/first-jack picks the dealer.
        stock = state.zones.get("stock")
        if len(stock.cards) < n:
            dealer = rng.randrange(n)
        else:
            picks: list[tuple[Seat, Card]] = []
            zones = state.zones
            for s in range(n):
                stock_after, taken = zones.get("stock").take_top(1)
                zones = zones.put("stock", None, stock_after)
                picks.append((s, taken[0]))
            if how == "highCut":
                dealer = max(picks, key=lambda sp: _rank_value(sp[1]))[0]
            elif how == "lowCut":
                dealer = min(picks, key=lambda sp: _rank_value(sp[1]))[0]
            else:  # firstJack: deal one at a time until a jack appears
                dealer = next((s for s, c in picks if _rank(c) == "J"), rng.randrange(n))
            # Return dealt cards to the bottom of the stock.
            for _s, c in picks:
                zones = zones.put("stock", None, zones.get("stock").add_bottom(c, False))
            state = replace(state, zones=zones)
    else:
        dealer = rng.randrange(n)
    return state, dealer % n


def _rank(card: Card) -> str:
    return card[:2] if card.startswith("10") else card[0]


def _rank_value(card: Card) -> int:
    r = _rank(card)
    order = {"A": 14, "K": 13, "Q": 12, "J": 11, "10": 10}
    try:
        return order.get(r, int(r))
    except ValueError:
        return 0


def _draw_top(zones: Zones, source: str) -> tuple[Zones, Card]:
    zone_after, taken = zones.get(source).take_top(1)
    return zones.put(source, None, zone_after), taken[0]


class _DealtTracker:
    """Records the last card placed into a non-stock zone during a deal."""

    def __init__(self) -> None:
        self.last: Card | None = None

    def note(self, card: Card) -> None:
        self.last = card


def _deal_packet(
    zones: Zones,
    packet: dict[str, Any],
    state: GameState,
    face_up: bool,
    tracker: _DealtTracker,
) -> Zones:
    """Deal one packet (the body of apply_deal's per-packet loop), noting
    every card placed so `lastDealt()` resolves."""
    target = packet["to"]
    scope = zones.scopes.get(target, "shared")
    if (
        "columns" in packet
        or "distribution" in packet
        or "pyramid" in packet
        or "rows" in packet
        or "fans" in packet
    ):
        return _deal_columns(zones, packet, target, scope)
    if "each" in packet:
        per = int(packet["each"])
        if scope == "seat":
            for _i in range(per):
                for s in range(state.num_seats):
                    zones, card = _draw_top(zones, "stock")
                    tracker.note(card)
                    zones = zones.put(target, s, zones.get(target, s).add(card, face_up))
        else:
            for _i in range(per):  # 'each' on a shared zone means that many total
                zones, card = _draw_top(zones, "stock")
                tracker.note(card)
                zones = zones.put(target, None, zones.get(target, None).add(card, face_up))
    elif "count" in packet:
        count = int(packet["count"])
        if scope == "seat":
            # Dealt round-robin until every seat has `count` or the stock is empty.
            hands: dict[Seat, list[Card]] = {s: [] for s in range(state.num_seats)}
            s = 0
            while any(len(h) < count for h in hands.values()) and len(zones.get("stock").cards) > 0:
                if len(hands[s]) < count:
                    zones, card = _draw_top(zones, "stock")
                    tracker.note(card)
                    hands[s].append(card)
                s = (s + 1) % state.num_seats
            for s2, cards in hands.items():
                for c in cards:
                    tracker.note(c)
                    zones = zones.put(target, s2, zones.get(target, s2).add(c, face_up))
        else:
            for _i in range(count):
                if len(zones.get("stock").cards) == 0:
                    break
                zones, card = _draw_top(zones, "stock")
                tracker.note(card)
                zones = zones.put(target, None, zones.get(target, None).add(card, face_up))
    return zones


def apply_deal(state: GameState, rng: random.Random) -> GameState:
    """Run the deal phase: shuffle, then distribute packets in the rules' order."""
    doc = state.ruleset
    params: dict[str, Any] = {}
    for p in doc["phases"]:
        if p.get("mechanic") == "deal":
            params = p.get("params", {})
            break
    state = shuffle_fresh_deck(state, rng)
    zones = state.zones
    tracker = _DealtTracker()
    for packet in params.get("packets", []):
        face_up = not bool(packet.get("faceDown"))
        zones = _deal_packet(zones, packet, state, face_up, tracker)
    turn = params.get("turnOver")
    if turn:
        n = int(turn.get("count", 1))
        # The turnOver is a courtesy flip (e.g. durak's trump): when the
        # deck is too small to turn the full count, turn what remains.
        n = min(n, len(zones.get(turn["from"]).cards))
        for _i in range(n):
            zones, card = _draw_top(zones, turn["from"])
            tracker.note(card)
            zones = zones.put(turn["to"], None, zones.get(turn["to"], None).add(card, True))
    flip = params.get("flipTop")
    if flip:
        # flipTop (Canfield CN-1.1): turn the top card of a zone face up in
        # place (the reserve's demon), without moving it.
        zone = zones.get(flip["zone"], None)
        if zone.cards:
            zones = zones.put(flip["zone"], None, zone.with_face(zone.cards[-1], True))
    then = params.get("then", [])
    mech = {**state.mech, "lastDealt": tracker.last} if tracker.last else state.mech
    state = replace(state, zones=zones, mech=mech)
    if then:
        from .context import build_ctx
        from .effects import run_effects
        from .trick import _load_defs

        state, ctx = build_ctx(state)
        _load_defs(state, ctx)
        state = run_effects(state, then, ctx)
    log_entry = {"event": "deal", "seats": state.num_seats}
    return replace(state, log=state.log + (log_entry,))


def _deal_columns(zones: Zones, packet: Mapping[str, Any], target: str, scope: str) -> Zones:
    """Solitaire tableau deal: row by row, last card of each column face up.

    A columned zone is keyed by column index as its owner, whether the zone is
    seat-scoped or shared (klondike's tableau is shared but columned).
    """
    if "pyramid" in packet:
        # Pyramid (PY-1.1): a triangular deal, rows 1..N, dealt row-major so
        # slot i in row r is column (r*(r+1))//2 + c. All cards face up.
        rows = int(packet["pyramid"])
        slot = 0
        for r in range(rows):
            for _c in range(r + 1):
                if len(zones.get("stock").cards) == 0:
                    return zones
                zones, card = _draw_top(zones, "stock")
                zones = zones.put(target, slot, zones.get(target, slot).add(card, True))
                slot += 1
        return zones
    if "fans" in packet:
        # La Belle Lucie (BL-1.1): `fans` fans of `each` cards, then the
        # remainder as a single extra fan; all face up.
        fans = int(packet["fans"])
        per = int(packet.get("each", 0))
        slot = 0
        for _f in range(fans):
            for _c in range(per):
                if len(zones.get("stock").cards) == 0:
                    return zones
                zones, card = _draw_top(zones, "stock")
                zones = zones.put(target, slot, zones.get(target, slot).add(card, True))
            slot += 1
        # The remainder counts as one more fan.
        if len(zones.get("stock").cards) > 0:
            zones, card = _draw_top(zones, "stock")
            zones = zones.put(target, slot, zones.get(target, slot).add(card, True))
            while len(zones.get("stock").cards) > 0:
                zones, card = _draw_top(zones, "stock")
                zones = zones.put(target, slot, zones.get(target, slot).add(card, True))
        return zones
    if "rows" in packet:
        # Gaps (GA-1.1): `rows` rows of `each` cards, dealt row-major, all
        # face up; cards whose rank is in `discardRanks` go to the discard
        # zone instead (the aces leave the play).
        rows = int(packet["rows"])
        per = int(packet.get("each", 0))
        discard_ranks = set(packet.get("discardRanks", []))
        discard_to = packet.get("discardTo", "discard")
        slot = 0
        for _r in range(rows):
            for _c in range(per):
                if len(zones.get("stock").cards) == 0:
                    return zones
                zones, card = _draw_top(zones, "stock")
                if _rank(card) in discard_ranks:
                    zones = zones.put(discard_to, None, zones.get(discard_to, None).add(card, True))
                else:
                    zones = zones.put(target, slot, zones.get(target, slot).add(card, True))
                    slot += 1
        return zones
    cols = int(packet.get("columns", len(str(packet.get("distribution", "")).split("-"))))
    dist = _column_distribution(packet, cols)
    top_face_up = bool(packet.get("topFaceUp"))
    all_face_up = bool(packet.get("allFaceUp"))
    face_up_count = packet.get("faceUpCount")
    remaining = list(dist)
    # A packet may ask for more cards than the deck holds (freecell's
    # tableau asks 54 of a 52-card deck); stop once the stock is dry
    # instead of spinning on a row that can never be completed.
    while any(k > 0 for k in remaining) and len(zones.get("stock").cards) > 0:
        for col in range(len(dist)):
            if remaining[col] <= 0 or len(zones.get("stock").cards) == 0:
                continue
            zones, card = _draw_top(zones, "stock")
            remaining[col] -= 1
            # faceUpCount (Yukon): the top N cards of each column are face
            # up, the rest face down; otherwise topFaceUp turns only the last
            # card, allFaceUp turns every card.
            if face_up_count is not None:
                face_up = remaining[col] < int(face_up_count)
            else:
                face_up = all_face_up or (top_face_up and remaining[col] == 0)
            zones = zones.put(target, col, zones.get(target, col).add(card, face_up))
    if packet.get("kingsToBottom"):
        # Baker's Dozen (BD-1.1): a king dealt into the top or middle of a
        # column moves to the bottom before play; several kings in one
        # column keep their order. Non-kings stay on top, in order.
        for col in range(len(dist)):
            zone = zones.get(target, col)
            if not zone.cards:
                continue
            kings = [
                (c, f) for c, f in zip(zone.cards, zone.faces, strict=False) if _rank(c) == "K"
            ]
            if not kings:
                continue
            rest = [(c, f) for c, f in zip(zone.cards, zone.faces, strict=False) if _rank(c) != "K"]
            ordered = rest + kings
            zones = zones.put(
                target,
                col,
                Zone(tuple(c for c, _ in ordered), tuple(f for _, f in ordered)),
            )
    return zones


def _column_distribution(packet: Mapping[str, Any], cols: int) -> list[int]:
    if "distribution" in packet:
        return [int(x) for x in str(packet["distribution"]).split("-")]
    if packet.get("ascending"):
        return list(range(1, cols + 1))
    each = int(packet.get("each", 0))
    return [each] * cols if each else [0] * cols
