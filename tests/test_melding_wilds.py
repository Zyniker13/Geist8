"""Jokers and wild cards (proposal 0001).

deck.jokers materialises Joker1..N; deck.wilds names ordinary wild ids;
the meld engine substitutes wilds into sets and runs; wildsWorth prices
melded wilds. The trick engine needs no change: suitOf/strength defs
cover jokers (the euchre left-bower pattern).
"""

from __future__ import annotations

from parlorlab.melding import all_melds
from parlorlab.state import deck_cards

WILDS = frozenset({"Joker1", "3H"})


def test_deck_cards_materialises_jokers() -> None:
    cards = deck_cards({"base": "french-52", "jokers": 2})
    assert len(cards) == 54
    assert cards[-2:] == ["Joker1", "Joker2"]
    assert deck_cards({"base": "french-52"})[-1] != "Joker1"
    assert len(deck_cards({"base": "french-52", "copies": 2, "jokers": 4})) == 108


def test_joker_rank_and_suit() -> None:
    from parlorlab.melding import _rank, _suit

    assert _rank("Joker2") == "Joker"
    assert _suit("Joker2") == ""
    from parlorlab.context import rank_index

    assert rank_index("natural", "Joker") > rank_index("natural", "A")


def test_wild_completes_set() -> None:
    melds = all_melds(("7C", "7D", "Joker1"), {"set"}, WILDS)
    assert ("7C", "7D", "Joker1") in melds


def test_wild_completes_run() -> None:
    melds = all_melds(("5H", "7H", "Joker1"), {"run"}, WILDS)
    assert any(m == ("5H", "Joker1", "7H") for m in melds)


def test_no_wilds_no_change() -> None:
    melds = all_melds(("7C", "7D", "8S"), {"set"}, frozenset())
    assert melds == []
    melds = all_melds(("4S", "5S", "6S"), {"run"}, frozenset())
    assert melds == [("4S", "5S", "6S")]


def test_wilds_play_end_to_end() -> None:
    """A joker deck plays through the real engine: jokers dealt, drawn,
    melded as substitutes, and the game reaches a finish."""
    doc = {
        "format": "parlor.ruleset/1",
        "id": "wilds.smoke",
        "game": "test",
        "version": 1,
        "zones": [
            {"id": "hand", "scope": "seat", "visibility": "owner"},
            {"id": "stock", "scope": "shared", "visibility": "public", "faceDown": True},
            {"id": "discard", "scope": "shared", "visibility": "public"},
            {"id": "meld", "scope": "seat", "visibility": "public"},
        ],
        "players": {"counts": [2], "default": 2, "teams": "none"},
        "deck": {"base": "french-52", "jokers": 2},
        "orders": {"natural": ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]},
        "options": [],
        "vars": {
            "score": {"scope": "seatMatch", "type": "int", "initial": "0"},
            "deadwood": {"scope": "seatDeal", "type": "int", "initial": "0"},
        },
        "defs": {},
        "setup": {"firstDealer": "first", "dealerRotation": "left"},
        "end": {
            "check": "afterDeal",
            "when": "seats().exists(s, match.score[s] >= 10)",
            "rank": "descending(match.score)",
            "ties": "impossible",
        },
        "phases": [
            {
                "id": "deal",
                "mechanic": "deal",
                "params": {
                    "packets": [{"to": "hand", "each": 7}],
                    "turnOver": {"from": "stock", "to": "discard", "count": 1},
                },
            },
            {
                "id": "turn",
                "mechanic": "melding.turn",
                "params": {
                    "draw": {"from": "stock", "orDiscard": "discard"},
                    "discard": {"to": "discard", "count": 1},
                    "melds": ["set", "run"],
                    "stockExhausted": {"endDeal": True},
                },
            },
            {
                "id": "score",
                "mechanic": "score",
                "params": {
                    "effects": [
                        {"let": "w", "be": "winner()"},
                        {"add": "match.score[w]", "value": "deal.deadwood[loser()]"},
                    ]
                },
            },
        ],
    }
    from parlorlab.engine import apply, is_finished, legal_moves, new_game

    state = new_game(doc, seed=3)
    ids = {str(c) for z in state.zones.entries.values() for c in z.cards}
    assert "Joker1" in ids and "Joker2" in ids
    moves = 0
    while not is_finished(state) and moves < 4000:
        ms = legal_moves(state)
        if not ms:
            break
        state = apply(state, ms[0])
        moves += 1
    assert is_finished(state), f"stuck after {moves} moves"
