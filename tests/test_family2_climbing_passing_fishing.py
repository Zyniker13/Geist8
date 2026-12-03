"""End-to-end + exact replay for the president/old-maid/go-fish triple.

President runs the climbing.round loop (lead a rung, beat or pass, pile
aside when everyone passed, first empty hand wins the deal and scores).
Old maid runs passing.turn (show a card, the next player pairs it or
takes it, one seat left holding cards ends the deal). Go fish runs
fishing.turn (ask a held rank, take all of it and go again, else draw;
four-of-a-kind set aside, refill to option size, deal ends on stock empty
or all sets). Each plays 100 seeded games to a finish under a
first-legal-move policy and replays exactly.
"""

import json

from parlorlab.engine import GameState, apply, is_finished, legal_moves, new_game

_CASES = [
    ("president.standard", 3000),
    ("old-maid.standard", 6000),
    ("go-fish.standard", 20000),
]


def _doc(name: str) -> dict:
    with open(f"inputs/rulesets/{name}.ruleset.json") as fh:
        return json.load(fh)


def _play(doc: dict, seed: int, cap: int) -> tuple[GameState, int]:
    state = new_game(doc, seed=seed)
    moves = 0
    while not is_finished(state) and moves < cap:
        ms = legal_moves(state)
        assert ms, f"stuck at move {moves}"
        state = apply(state, ms[0])
        moves += 1
    return state, moves


def _record(doc: dict, seed: int, cap: int) -> list[dict]:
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


def _assert_replay_exact(doc: dict, seed: int, cap: int) -> None:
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


def test_president_hundred_games_finish() -> None:
    doc = _doc("president.standard")
    moves_seen = []
    for seed in range(1, 101):
        state, moves = _play(doc, seed, 3000)
        assert is_finished(state), f"seed {seed} did not finish"
        moves_seen.append(moves)
    assert max(moves_seen) <= 3000


def test_old_maid_hundred_games_finish() -> None:
    doc = _doc("old-maid.standard")
    moves_seen = []
    for seed in range(1, 101):
        state, moves = _play(doc, seed, 6000)
        assert is_finished(state), f"seed {seed} did not finish"
        moves_seen.append(moves)
    assert max(moves_seen) <= 6000


def test_go_fish_hundred_games_finish() -> None:
    doc = _doc("go-fish.standard")
    moves_seen = []
    for seed in range(1, 101):
        state, moves = _play(doc, seed, 20000)
        assert is_finished(state), f"seed {seed} did not finish"
        moves_seen.append(moves)
    assert max(moves_seen) <= 20000


def test_family2_remaining_replay_exact() -> None:
    for name, cap in _CASES:
        _assert_replay_exact(_doc(name), seed=1, cap=cap)
        _assert_replay_exact(_doc(name), seed=7, cap=cap)
