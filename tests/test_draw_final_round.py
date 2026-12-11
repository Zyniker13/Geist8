"""draw.turn knock.finalRound (decision 0055): the knock's final round."""

import json

from parlorlab.engine import apply, legal_moves, new_game
from parlorlab.load import load_ruleset

_RULESET = {
    "format": "parlor.ruleset/1",
    "id": "draw-final-test.standard",
    "game": "draw-final-test",
    "kind": "base",
    "version": "1.0.0",
    "engine": ">=1.0",
    "name": {"key": "g", "default": "Draw Final Test"},
    "summary": {"key": "s", "default": "test"},
    "classification": {"pagat": "test", "objective": "test", "tags": ["test"]},
    "sources": [{"id": "t", "title": "t", "url": "https://example.com", "role": "primary"}],
    "players": {"counts": [3], "default": 3, "teams": "none"},
    "deck": {"base": "french-52"},
    "orders": {"natural": ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]},
    "options": [],
    "rules": [],
    "zones": [
        {"id": "layout", "scope": "seat", "visibility": "owner"},
        {"id": "stock", "scope": "shared", "visibility": "public", "faceDown": True},
        {"id": "discard", "scope": "shared", "visibility": "public"},
    ],
    "vars": {"score": {"scope": "seatMatch", "type": "int", "initial": "0"}},
    "defs": {},
    "setup": {"dealerRotation": "left", "firstDealer": "random"},
    "phases": [
        {
            "id": "deal",
            "mechanic": "deal",
            "rule": "T",
            "params": {
                "packets": [
                    {"to": "layout", "each": 6},
                    {"to": "discard", "count": 1, "faceUp": True},
                ]
            },
        },
        {
            "id": "play",
            "mechanic": "draw.turn",
            "rule": "T",
            "params": {"knock": {"finalRound": True}},
        },
        {"id": "score", "mechanic": "score", "rule": "T", "params": {"effects": []}},
    ],
    "end": {"check": "afterDeal", "when": "false", "rank": "none", "ties": "impossible"},
    "display": {"layout": "around-table"},
    "ai": {"profile": "random", "params": {}},
}


def _doc() -> dict:
    path = "/tmp/parlor-draw-final-test.json"
    with open(path, "w") as f:
        json.dump(_RULESET, f)
    return load_ruleset(path)


def _knock_and_count_final_rounds(seed: int) -> int:
    st = new_game(_doc(), seed=seed)
    knock = next(m for m in legal_moves(st) if m.get("call") == "knock")
    st = apply(st, knock)
    assert st.mech.get("draw_in_final"), "knock did not open the final round"
    turns = 0
    while not st.mech.get("draw_final_done") and turns < 10:
        moves = [m for m in legal_moves(st) if m.get("drawFrom")]
        if not moves:
            break
        st = apply(st, moves[0])
        turns += 1
    assert st.mech.get("draw_final_done"), "final round never completed"
    return turns


def test_final_round_gives_each_other_seat_one_turn():
    """A 3-seat knock gives the other 2 seats exactly one final turn each."""
    for seed in (5, 6, 7):
        assert _knock_and_count_final_rounds(seed) == 2


def test_no_knock_move_during_the_final_round():
    """During the final round the knock move is suppressed (no second knock)."""
    st = new_game(_doc(), seed=5)
    knock = next(m for m in legal_moves(st) if m.get("call") == "knock")
    st = apply(st, knock)
    moves = [m for m in legal_moves(st) if m.get("call") == "knock"]
    assert not moves, "a knock was still offered during the final round"
