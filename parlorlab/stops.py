"""stops.play: the Michigan / Tripoli matching (stops) stage.

MICH-3.1: players hold their cards and play a running sequence up each
suit. The leader leads any suit's lowest card they hold; the holder of the
next higher card of that suit must play it; play continues up the suit
until the ace is reached or no one holds the next card (a stop). The player
who played the stop or the ace leads again, any suit except the one just
played.

MICH-3.2: when a stop is reached, the last player to play (the one who
stopped or played the ace) leads the next suit.

MICH-3.3: a player who cannot lead (all their cards are in the suit just
played) passes the lead to their left; the play ends when no one can lead a
different suit.

MICH-3.4: the first player to empty their hand ends the play and wins the
kitty plus one chip from each player per card they hold.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .engine import applier, handler
from .state import Card, GameState

_MECH = "stops.play"

_ORDER = ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]


def _rank_of(card: Card) -> str:
    return card[:2] if card.startswith("10") else card[0]


def _rank_value(card: Card) -> int:
    return _ORDER.index(_rank_of(card))


def _suit(card: Card) -> str:
    return card[-1]


def _next_rank(rank: str) -> str | None:
    i = _ORDER.index(rank)
    return _ORDER[i + 1] if i + 1 < len(_ORDER) else None


def stops_enter(state: GameState) -> GameState:
    """stops.play starts with the left of the dealer leading."""
    turn = (int(state.dealer) + 1) % int(state.num_seats)
    return replace(state, mech={**state.mech, "stops_turn": turn, "stops_suit": None})


def stops_done(state: GameState) -> bool:
    """MICH-3.4: a player with no cards ends the play. MICH-3.3: when no one
    can lead a different suit (every seat's whole hand is the suit just
    played), the play ends too — everyone puts their remaining cards into the
    kitty. Without that second condition a same-suit endgame loops forever:
    every seat's only lead is excluded, so every seat passes, forever."""
    if any(not state.zones.cards_of("hand", s) for s in range(int(state.num_seats))):
        return True
    # No one can lead: every seat with cards has only the excluded suit.
    last_suit = state.mech.get("stops_suit")
    if last_suit is None:
        return False
    for s in range(int(state.num_seats)):
        hand = state.zones.cards_of("hand", s)
        if hand and any(_suit(c) != last_suit for c in hand):
            return False  # this seat can lead a different suit
    return True


def _legal_leads(state: GameState, seat: int) -> list[str]:
    """The suits the seat may lead: any suit they hold, except the suit just
    played (MICH-3.2). After a stop the lead passes until a seat holds a
    different suit; a seat whose whole hand is the just-played suit passes."""
    hand = state.zones.cards_of("hand", seat)
    if not hand:
        return []
    last_suit = state.mech.get("stops_suit")
    suits = {_suit(c) for c in hand}
    if last_suit is not None:
        suits.discard(last_suit)
    return sorted(suits)


def stops_moves(state: GameState) -> list[dict[str, Any]]:
    seat = int(state.mech.get("stops_turn", 0))
    hand = state.zones.cards_of("hand", seat)
    if not hand:
        return [{"seat": seat, "call": "pass"}]
    lead = state.mech.get("stops_lead")
    if lead is None:
        # Leading: the lowest card of any leadable suit (MICH-3.1).
        moves = []
        for suit in _legal_leads(state, seat):
            cards = [c for c in hand if _suit(c) == suit]
            lowest = min(cards, key=_rank_value)
            moves.append({"seat": seat, "play": str(lowest)})
        if not moves:
            moves = [{"seat": seat, "call": "pass"}]
        return moves
    # Following: the next higher card of the led suit, if held (MICH-3.1).
    suit = str(lead["suit"])
    if seat == int(lead["seat"]):
        # The run is exhausted (a stop or the ace): the last player to play
        # leads on (MICH-3.2), any suit except the one just played.
        moves = []
        for s in _legal_leads(state, seat):
            cards = [c for c in hand if _suit(c) == s]
            lowest = min(cards, key=_rank_value)
            moves.append({"seat": seat, "play": str(lowest)})
        if not moves:
            moves = [{"seat": seat, "call": "pass"}]
        return moves
    need = _next_rank(str(lead["rank"]))
    if need is None:
        # The ace was played and the turn has not reached the ace player:
        # the run rotates until it does (MICH-3.2).
        return [{"seat": seat, "call": "skip"}]
    for card in hand:
        if _suit(card) == suit and _rank_of(card) == need:
            return [{"seat": seat, "play": str(card)}]
    # No next-higher card: this seat cannot play; the run continues to the
    # next seat (MICH-3.1 — a seat without the card simply does not play).
    return [{"seat": seat, "call": "skip"}]


def stops_apply(state: GameState, move: dict[str, Any]) -> GameState:
    seat = int(move["seat"])
    if move.get("call") == "skip":
        # A follower without the next card: the run continues, the lead is
        # kept (MICH-3.1).
        return replace(
            state,
            mech={**state.mech, "stops_turn": (seat + 1) % int(state.num_seats)},
            log=state.log + ({"event": "stopsSkip", "seat": seat},),
        )
    if move.get("call") == "pass":
        # MICH-3.3: pass the lead to the left. The just-played suit stays
        # excluded (the next seat must lead a different suit too).
        return replace(
            state,
            mech={
                **state.mech,
                "stops_turn": (seat + 1) % int(state.num_seats),
                "stops_lead": None,
            },
            log=state.log + ({"event": "stopsPass", "seat": seat},),
        )
    card = Card(str(move["play"]))
    hand = state.zones.get("hand", seat)
    zones = state.zones.put("hand", seat, hand.remove_all((card,)))
    lead = state.mech.get("stops_lead")
    if lead is None:
        # A new lead: start a suit run.
        state = replace(
            state,
            zones=zones,
            mech={
                **state.mech,
                "stops_lead": {"seat": seat, "suit": _suit(card), "rank": _rank_of(card)},
                "stops_suit": _suit(card),
                "stops_turn": (seat + 1) % int(state.num_seats),
            },
            log=state.log + ({"event": "stopsLead", "seat": seat, "card": str(card)},),
        )
    else:
        # Following the run.
        state = replace(
            state,
            zones=zones,
            mech={
                **state.mech,
                "stops_lead": {"seat": seat, "suit": _suit(card), "rank": _rank_of(card)},
                "stops_turn": (seat + 1) % int(state.num_seats),
            },
            log=state.log + ({"event": "stopsPlay", "seat": seat, "card": str(card)},),
        )
    return state


def legal_stops_moves(state: GameState, _phase: dict[str, Any]) -> list[dict[str, Any]]:
    return stops_moves(state)


handler(_MECH)(legal_stops_moves)


def apply_stops_move(state: GameState, move: dict[str, Any], _phase: dict[str, Any]) -> GameState:
    return stops_apply(state, move)


applier(_MECH)(apply_stops_move)
