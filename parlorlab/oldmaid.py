"""passing.turn: old-maid style show-and-match turns.

On your turn you show one card from your hand to the next player. If they
hold the matching rank they take both cards as a pair, set them aside and
go again; if not they keep the shown card and the turn passes to them. The
deal ends when only one seat still holds cards (endDealWhen: oneSeatLeft).
Old-maid.standard is the catalogue's only user so far.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .engine import applier, handler
from .state import Card, GameState

# mech keys: om_turn (seat showing), om_shown (card on offer or None),
# om_done (deal finished).


def _params(state: GameState) -> dict[str, Any]:
    from .engine import _current_phase

    params: dict[str, Any] = _current_phase(state).get("params", {})
    return params


def _rank_of(card: Card) -> str:
    return card[:2] if card.startswith("10") else card[0]


def on_phase_enter(state: GameState) -> GameState:
    return replace(
        state, mech={**state.mech, "om_turn": state.mech.get("om_turn", 0), "om_shown": None}
    )


def legal_moves(state: GameState, _phase: dict[str, Any]) -> list[dict[str, Any]]:
    seat = int(state.mech.get("om_turn", 0))
    shown = state.mech.get("om_shown")
    hand = tuple(state.zones.cards_of("hand", seat))
    if shown is None:
        if not hand:
            return [{"seat": seat, "call": "pass"}]
        return [{"seat": seat, "show": c} for c in sorted(hand)]
    # The next seat answers: pair if they hold the rank, else keep it.
    nxt = (seat + 1) % state.num_seats
    nhand = tuple(state.zones.cards_of("hand", nxt))
    rank = _rank_of(shown)
    if any(_rank_of(c) == rank for c in nhand):
        match = next(c for c in sorted(nhand) if _rank_of(c) == rank)
        return [{"seat": nxt, "takePair": [shown, match]}]
    return [{"seat": nxt, "keepShown": shown}]


def apply_move(state: GameState, move: dict[str, Any], rng: Any) -> GameState:
    seat = int(move["seat"])
    if move.get("call") == "pass":
        # Empty-hand seat: hand over the turn, offer nothing.
        state = replace(state, mech={**state.mech, "om_turn": (seat + 1) % state.num_seats})
        return replace(state, log=state.log + ({"event": "pass", "seat": seat},))
    if move.get("show") is not None:
        shown = str(move["show"])
        hand = state.zones.get("hand", seat)
        zones = state.zones.put("hand", seat, hand.remove_all((shown,)))
        state = replace(state, zones=zones)
        state = replace(state, mech={**state.mech, "om_turn": seat, "om_shown": shown})
        return replace(state, log=state.log + ({"event": "show", "seat": seat, "card": shown},))
    shown = str(state.mech.get("om_shown", ""))
    nxt = (int(state.mech.get("om_turn", 0)) + 1) % state.num_seats
    if move.get("takePair"):
        match = str(move["takePair"][1])
        nhand = state.zones.get("hand", nxt)
        pairs = state.zones.get("pairs", nxt)
        # The shown card left the shower's hand at show time; only the
        # answering card is still in play — move both into the pair zone.
        zones = state.zones.put("hand", nxt, nhand.remove_all((match,)))
        zones = zones.put("pairs", nxt, pairs.extend((shown, match)))
        state = replace(state, zones=zones)
        state = replace(state, mech={**state.mech, "om_turn": nxt, "om_shown": None})
        return replace(
            state, log=state.log + ({"event": "pair", "seat": nxt, "cards": [shown, match]},)
        )
    # No match: the shown card joins the answerer's hand; their turn.
    nhand = state.zones.get("hand", nxt)
    zones = state.zones.put("hand", nxt, nhand.add(shown))
    state = replace(state, zones=zones)
    state = replace(state, mech={**state.mech, "om_turn": nxt, "om_shown": None})
    return replace(state, log=state.log + ({"event": "keep", "seat": nxt, "card": shown},))


def oldmaid_done(state: GameState) -> bool:
    params = _params(state)
    if str(params.get("endDealWhen", "oneSeatLeft")) != "oneSeatLeft":
        return False
    holding = sum(1 for s in range(int(state.num_seats)) if state.zones.cards_of("hand", s))
    return holding <= 1


handler("passing.turn")(legal_moves)
applier("passing.turn")(apply_move)
