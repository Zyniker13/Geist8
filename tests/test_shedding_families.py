"""End-to-end + exact replay for the shedding/rummy family.

Crazy eights is the first shedding-family ruleset; it runs under a
first-legal-move policy through the shedding.turn loop (draw when you
cannot play, eights name the next suit, the stock is recycled from the
discard pile when it runs out) and scores ascending (lowest total wins).
"""

import json

from parlorlab.engine import GameState, apply, is_finished, legal_moves, new_game

_CASES = [
    ("crazy-eights.standard", "seat"),
]


def _doc(name: str) -> dict:
    with open(f"inputs/rulesets/{name}.ruleset.json") as fh:
        return json.load(fh)


def _play(doc: dict, seed: int, cap: int = 4000) -> tuple[GameState, int]:
    state = new_game(doc, seed=seed)
    moves = 0
    while not is_finished(state) and moves < cap:
        ms = legal_moves(state)
        assert ms, f"stuck at move {moves}"
        state = apply(state, ms[0])
        moves += 1
    return state, moves


def _record(doc: dict, seed: int, cap: int = 4000) -> list[dict]:
    state = new_game(doc, seed=seed)
    moves: list[dict] = []
    for _ in range(cap):
        if is_finished(state):
            break
        ms = legal_moves(state)
        assert ms
        moves.append(ms[0])
        state = apply(state, ms[0])
    return moves


def _assert_replay_exact(doc: dict, seed: int, cap: int = 4000) -> None:
    state, _moves = _play(doc, seed, cap)
    assert is_finished(state)
    replayed = new_game(doc, seed=seed)
    for move in _record(doc, seed, cap):
        replayed = apply(replayed, move)
    assert is_finished(replayed)
    assert replayed.log == state.log
    for scope in ("seat", "team"):
        table = state.vars[scope].get("score")
        if table:
            assert replayed.vars[scope].get("score") == table


def test_crazy_eights_hundred_games_finish() -> None:
    doc = _doc("crazy-eights.standard")
    moves_seen = []
    for seed in range(1, 101):
        state, moves = _play(doc, seed)
        assert is_finished(state), f"seed {seed} did not finish"
        scores = state.vars["seat"].get("score", {})
        assert any(v > 0 for v in scores.values()) or all(v == 0 for v in scores.values())
        moves_seen.append(moves)
    assert max(moves_seen) <= 4000


def test_crazy_eights_replay_exact() -> None:
    _assert_replay_exact(_doc("crazy-eights.standard"), seed=1)
    _assert_replay_exact(_doc("crazy-eights.standard"), seed=7)


def test_crazy_eights_wild_changes_suit_and_recycles() -> None:
    doc = _doc("crazy-eights.standard")
    seen_suit = False
    seen_recycle = False
    for seed in range(1, 21):
        state, _ = _play(doc, seed)
        seen_suit = seen_suit or any(e.get("event") == "suit" for e in state.log)
        seen_recycle = seen_recycle or any(e.get("event") == "recycle" for e in state.log)
    assert seen_suit, "no eight ever named a suit in 20 games"
    assert seen_recycle, "no stock recycle happened in 20 games"
