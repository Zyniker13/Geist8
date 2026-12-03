"""meld.declare: score meld patterns held by the declaring side.

The catalogue's pinochle rulesets declare melds by name in the phase params
and give their values in prose rules. The interpreter detects the patterns
in the declaring seats' hands and runs the phase's effects with
`meldTotal()` bound to the computed total.

Detection follows the catalogue's own meld definitions:
- pinochle.standard (PIN-3.2): pinochle (A,10,9,9,K of one suit) 40, marriage
  (K,Q of one suit) 15 per pair, four of a kind 25, run of four-plus in
  sequence 10 per card.
- pinochle.double-deck (PDD-3.2): trump run (A,10,K,Q,J) 15/150/225/300 by
  copies, royal marriage (K,Q of trump) 4/8/12/16, side marriage 2/4/6/8,
  pinochle (JD,QS) 4/30/60/90, rounds (aces/kings/queens/jacks) 10/8/6/4
  per copy shown, doubled when all four copies are shown.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import replace
from typing import Any

from .context import build_ctx
from .effects import run_effects
from .engine import _APPLIERS, _current_phase, handler
from .expr import EvalContext
from .state import Card, GameState, Seat


def _rank(card: Card) -> str:
    return card[:-1] if card.startswith("10") else card[0]


def _suit(card: Card) -> str:
    return card[-1]


def _legal_meld_moves(state: GameState, _phase: dict[str, Any]) -> list[dict[str, Any]]:
    """No choices: the declaration is computed, so expose one marker move."""
    return [{"declare": True}]


def _apply_meld_move(state: GameState, move: dict[str, Any], rng: Any) -> GameState:
    params = _current_phase(state).get("params", {})
    _, ctx = build_ctx(state)
    total = _meld_total(state, params)
    functions = dict(ctx.functions)
    functions["meldTotal"] = lambda: total
    inner = EvalContext(lookup=ctx.lookup, functions=functions)
    state = run_effects(state, list(params.get("effects", [])), inner)
    state = replace(state, mech={**state.mech, "meld_done": True})
    return replace(state, log=state.log + ({"event": "meld", "points": total},))


handler("meld.declare")(_legal_meld_moves)

# The engine resolves appliers from _APPLIERS only; register this mechanic
# with the same signature (state, move, rng) the other mechanics use.
_APPLIERS.setdefault("meld.declare", _apply_meld_move)


def _meld_total(state: GameState, params: dict[str, Any]) -> int:
    melds = set(params.get("melds", []))
    seats = _declaring_seats(state, params)
    cards: list[Card] = []
    for s in seats:
        cards.extend(state.zones.cards_of("hand", s))
    trump = state.vars["deal"].get("trump", {}).get(0)
    if _standard_ruleset(state):
        return _standard_total(cards, melds)
    return _double_deck_total(cards, melds, str(trump) if trump else None)


def _standard_ruleset(state: GameState) -> bool:
    return str(state.mech.get("meld_values", "standard")) == "standard"


def _declaring_seats(state: GameState, params: dict[str, Any]) -> list[Seat]:
    declarer = state.vars["deal"].get("declarer", {}).get(0)
    if declarer is None:
        return list(range(state.num_seats))
    seats = [int(declarer)]
    partner = (int(declarer) + state.num_seats // 2) % state.num_seats
    seats.append(partner)
    return seats


def _standard_total(cards: list[Card], melds: set[str]) -> int:
    """Catalogue pinochle.standard meld values (PIN-3.2)."""
    total = 0
    suits = ("C", "D", "H", "S")
    for suit in suits:
        ranks = Counter(_rank(c) for c in cards if _suit(c) == suit)
        # pinochle (PIN-3.2): ace, ten, king and two nines of one suit = 40
        if ("pinochle" in melds or "doublePinochle" in melds) and all(
            (ranks.get("A"), ranks.get("10"), ranks.get("K"), ranks.get("9", 0) >= 2)
        ):
            total += 40
        # marriage: king + queen of one suit = 15 per pair (30 double)
        if "marriage" in melds:
            total += 15 * min(ranks.get("K", 0), ranks.get("Q", 0))
        # run: four-plus cards in sequence (A,K,Q,J,10) = 10 per card
        if "run" in melds:
            uniq = sum(1 for r in ("A", "K", "Q", "J", "10") if ranks.get(r))
            if uniq >= 4:
                total += 10 * uniq
    # four of a kind (any rank, all four suits) = 25
    if "set" in melds:
        ranks = Counter(_rank(c) for c in cards)
        total += 25 * sum(1 for r, n in ranks.items() if n >= 4)
    return total


def _double_deck_total(cards: list[Card], melds: set[str], trump: str | None) -> int:
    """Catalogue pinochle.double-deck meld values (PDD-3.2)."""
    total = 0
    ranks = Counter(_rank(c) for c in cards)
    if "run" in melds and trump:
        counts = Counter(
            _rank(c) for c in cards if _suit(c) == trump and _rank(c) in ("A", "10", "K", "Q", "J")
        )
        copies = min(counts.get(r, 0) for r in ("A", "10", "K", "Q", "J"))
        if copies:
            total += {1: 15, 2: 150, 3: 225, 4: 300}.get(copies, 0)
    if "royalMarriage" in melds and trump:
        pairs = min(
            sum(1 for c in cards if c == f"K{trump}"),
            sum(1 for c in cards if c == f"Q{trump}"),
        )
        total += {1: 4, 2: 8, 3: 12, 4: 16}.get(pairs, 0)
    if "marriage" in melds:
        for suit in ("C", "D", "H", "S"):
            if trump and suit == trump:
                continue
            pairs = min(
                sum(1 for c in cards if c == f"K{suit}"),
                sum(1 for c in cards if c == f"Q{suit}"),
            )
            total += {1: 2, 2: 4, 3: 6, 4: 8}.get(pairs, 0)
    if "pinochle" in melds:
        pairs = min(
            sum(1 for c in cards if c == "JD"),
            sum(1 for c in cards if c == "QS"),
        )
        total += {1: 4, 2: 30, 3: 60, 4: 90}.get(pairs, 0)
    if "rounds" in melds:
        for rank, per in (("A", 10), ("K", 8), ("Q", 6), ("J", 4)):
            n = ranks.get(rank, 0)
            if n >= 4:
                total += per * n * (2 if n == 4 else 1)
    return total
