"""Cribbage plays end to end: discard, starter cut, pegging, show, match end."""

import json

from parlorlab.engine import GameState, apply, is_finished, legal_moves, new_game

_PATH = "inputs/examples/cribbage.six-card.ruleset.json"


def _play(doc: dict, seed: int, cap: int = 4000) -> tuple[GameState, int]:
    state = new_game(doc, seed=seed)
    moves = 0
    while not is_finished(state) and moves < cap:
        ms = legal_moves(state)
        assert ms, f"stuck at move {moves}"
        state = apply(state, ms[0])
        moves += 1
    return state, moves


def _doc() -> dict:
    with open(_PATH) as f:
        return json.load(f)


def test_cribbage_plays_to_121() -> None:
    state, moves = _play(_doc(), seed=2)
    assert is_finished(state)
    scores = state.vars["seat"]["score"]
    winner = max(scores, key=lambda s: scores[s])
    assert scores[winner] >= 121
    assert moves < 4000


def test_cribbage_replay_exact() -> None:
    doc = _doc()
    state, moves = _play(doc, seed=2)
    replayed = new_game(doc, seed=2)
    for _ in range(moves):
        replayed = apply(replayed, legal_moves(replayed)[0])
    assert is_finished(replayed)
    assert replayed.vars["seat"]["score"] == state.vars["seat"]["score"]
    assert len(replayed.log) == len(state.log)


def test_cribbage_deal_structure() -> None:
    doc = _doc()
    state = new_game(doc, seed=2)
    # 6 cards each; drive both discards per seat, then the crib holds 4.
    for _ in range(30):
        if state.ruleset["phases"][state.phase_index].get("mechanic") != ("exchange.discardTo"):
            break
        ms = legal_moves(state)
        first = next((m for m in ms if m["seat"] == 0), ms[0])
        state = apply(state, first)
    assert len(state.zones.cards_of("hand", 0)) == 4
    assert len(state.zones.cards_of("hand", 1)) == 4
    assert len(state.zones.cards_of("crib", None)) == 4
