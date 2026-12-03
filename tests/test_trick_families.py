"""End-to-end + exact replay for the trick-taking family beyond the examples.

Hearts, euchre and bridge are covered by their own example-driven tests; this
file adds whist, pitch, belote, manille and briscola under a first-legal-move
policy (no bidding in these rulesets), plus the interpreter fixes each one
exercised (lastDealt, trick folds, list-key reads, draw-after-trick).
"""

import json

from parlorlab.engine import GameState, apply, is_finished, legal_moves, new_game

_CASES = [
    ("whist.standard", "seat"),
    ("pitch.standard", "seat"),
    ("belote.standard", "seat"),
    ("manille.standard", "seat"),
    ("briscola.standard", "seat"),
    ("oh-hell.standard", "seat"),
]


def _doc(name: str) -> dict:
    with open(f"inputs/rulesets/{name}.ruleset.json") as fh:
        return json.load(fh)


def _play(doc: dict, seed: int, cap: int = 2500) -> tuple[GameState, int]:
    state = new_game(doc, seed=seed)
    moves = 0
    while not is_finished(state) and moves < cap:
        ms = legal_moves(state)
        assert ms, f"stuck at move {moves}"
        state = apply(state, ms[0])
        moves += 1
    return state, moves


def _assert_replay_exact(doc: dict, seed: int, cap: int = 2500) -> None:
    state, moves = _play(doc, seed, cap)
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


def _record(doc: dict, seed: int, cap: int = 2500) -> list[dict]:
    state = new_game(doc, seed=seed)
    moves: list[dict] = []
    for _ in range(cap):
        if is_finished(state):
            break
        ms = legal_moves(state)
        assert ms
        move = ms[0]
        moves.append(move)
        state = apply(state, move)
    return moves


def test_whist_plays_and_replays() -> None:
    doc = _doc("whist.standard")
    state, moves = _play(doc, seed=1)
    assert is_finished(state)
    assert state.mech.get("lastDealt") is not None  # trump came from the deal
    _assert_replay_exact(doc, seed=1)


def test_pitch_plays_and_replays() -> None:
    doc = _doc("pitch.standard")
    state, moves = _play(doc, seed=1)
    assert is_finished(state)
    _assert_replay_exact(doc, seed=1)


def test_belote_plays_and_replays() -> None:
    doc = _doc("belote.standard")
    state, moves = _play(doc, seed=1)
    assert is_finished(state)
    _assert_replay_exact(doc, seed=1)


def test_manille_plays_and_replays() -> None:
    doc = _doc("manille.standard")
    state, moves = _play(doc, seed=1)
    assert is_finished(state)
    _assert_replay_exact(doc, seed=1)


def test_briscola_plays_and_replays() -> None:
    doc = _doc("briscola.standard")
    state, moves = _play(doc, seed=1)
    assert is_finished(state)
    # A full briscola deal scores all 120 card points across the two seats.
    scores = state.vars["seat"].get("score", {})
    if scores:
        assert sum(int(v) for v in scores.values()) == 120
    _assert_replay_exact(doc, seed=1)


def test_five_seeded_runs_finish() -> None:
    for name, _scope in _CASES:
        for seed in (1, 2, 3):
            doc = _doc(name)
            state, _moves = _play(doc, seed=seed)
            assert is_finished(state), f"{name} seed {seed} never finished"


def test_oh_hell_hundred_games_finish() -> None:
    # Oh Hell finishes deterministically under first-legal play (bids are
    # all zero and every ducked trick is exact): M2's 100-game bar.
    doc = _doc("oh-hell.standard")
    moves_seen = []
    for seed in range(1, 101):
        state, moves = _play(doc, seed=seed, cap=4000)
        assert is_finished(state), f"oh-hell seed {seed} never finished"
        moves_seen.append(moves)
    assert min(moves_seen) > 0 and max(moves_seen) <= 1000


def test_spades_plays_legally_end_to_end() -> None:
    # Spades scores rule-exactly but cannot reach its 100-point target
    # under symmetric naive play (bag-accrual treadmill); see
    # docs/SUPPORT.md. Assert legal play through deal cycles and scoring
    # instead of a finish.
    doc = _doc("spades.standard")
    state = new_game(doc, seed=1)
    moves = 0
    while moves < 3000:
        ms = legal_moves(state)
        assert ms, f"stuck at move {moves}"
        state = apply(state, ms[0])
        moves += 1
        if state.finished:
            break
    scores = sum(1 for e in state.log if e.get("event") == "score")
    assert moves == 3000, "spades stalled before 25 deals"
    assert scores >= 20, f"only {scores} scoring cycles in 3000 moves"
