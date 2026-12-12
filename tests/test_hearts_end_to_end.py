"""M1 acceptance for trick games: hearts plays end-to-end and replays exactly."""

import json
from pathlib import Path

from parlorlab.engine import apply, is_finished, legal_moves, new_game

ROOT = Path(__file__).resolve().parent.parent
from parlorlab.paths import INPUTS  # noqa: E402


def _hearts() -> dict:
    return json.loads((INPUTS / "examples" / "hearts.standard.ruleset.json").read_text())


def _play(doc: dict, seed: int, max_moves: int = 2000):
    state = new_game(doc, seed=seed)
    moves = 0
    while not is_finished(state) and moves < max_moves:
        ms = legal_moves(state)
        if not ms:
            break
        move = min(ms, key=lambda m: (m.get("seat", -1), m.get("play", m.get("pass", [""])[0])))
        state = apply(state, move)
        moves += 1
    return state, moves


def test_hearts_finishes_within_bounds() -> None:
    state, moves = _play(_hearts(), seed=7)
    assert is_finished(state)
    # 4-5 moves per trick + passes + scoring; well under the bound
    assert moves < 1000
    scores = state.vars["seat"]["score"]
    assert any(v >= 100 for v in scores.values())


def test_hearts_replay_is_exact() -> None:
    log_a = json.dumps(list(_play(_hearts(), seed=11)[0].log), sort_keys=True)
    log_b = json.dumps(list(_play(_hearts(), seed=11)[0].log), sort_keys=True)
    assert log_a == log_b
    log_c = json.dumps(list(_play(_hearts(), seed=12)[0].log), sort_keys=True)
    assert log_a != log_c


def test_hearts_first_deal_passes_left() -> None:
    state, _ = _play(_hearts(), seed=2)
    first_passes = [e for e in state.log if e.get("event") == "pass"][:4]
    assert len(first_passes) == 4
    # Deal 0 of leftRightAcrossHold passes left: seat s -> (s+1) % 4.
    assert all(e["to"] == (e["seat"] + 1) % 4 for e in first_passes)


def test_hearts_scores_points_for_penalty_cards() -> None:
    state, _ = _play(_hearts(), seed=7)
    scores = state.vars["seat"]["score"]
    # over 6-7 deals someone has points; the winner is the minimum
    total = sum(scores.values())
    assert total > 0
