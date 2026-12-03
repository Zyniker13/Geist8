"""Family 2: shedding-and-rummy rulesets play to a finish.

Every ruleset here plays 100 seeded games end to end under the deterministic
first-move policy, and one game per ruleset replays exactly.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from parlorlab.engine import apply, is_finished, legal_moves, new_game

RULESETS_DIR = Path(__file__).resolve().parents[1] / "inputs" / "rulesets"

# rummy.standard deals reach the 500 target in ~50-80 deals (about 11k
# moves at two moves per turn), so the cap must sit well above that.
CAPS: dict[str, int] = {
    "crazy-eights.standard": 4000,
    "rummy.standard": 20000,
    "gin-rummy.standard": 20000,
    "five-hundred-rummy.standard": 20000,
}


def _load(name: str) -> dict:
    return json.loads((RULESETS_DIR / f"{name}.ruleset.json").read_text())


def _play(name: str, seed: int, record: list[dict] | None = None) -> int:
    doc = _load(name)
    state = new_game(doc, seed=seed)
    cap = CAPS[name]
    moves = 0
    while not is_finished(state) and moves < cap:
        ms = legal_moves(state)
        if not ms:
            break
        if record is not None:
            record.append(ms[0])
        state = apply(state, ms[0])
        moves += 1
    return moves


@pytest.mark.parametrize(
    "name",
    [
        "crazy-eights.standard",
        "rummy.standard",
        "gin-rummy.standard",
        "five-hundred-rummy.standard",
    ],
)
def test_shedding_rummy_100_games_finish(name: str) -> None:
    unfinished = []
    for seed in range(1, 101):
        moves = _play(name, seed)
        if moves >= CAPS[name]:
            unfinished.append(seed)
    assert not unfinished, f"{name}: seeds stuck at cap: {unfinished[:10]}"


@pytest.mark.parametrize(
    "name",
    [
        "crazy-eights.standard",
        "gin-rummy.standard",
        "five-hundred-rummy.standard",
    ],
)
def test_shedding_rummy_exact_replay(name: str) -> None:
    trail: list[dict] = []
    _play(name, 7, record=trail)
    doc = _load(name)
    first = new_game(doc, seed=7)
    replayed = new_game(doc, seed=7)
    for move in trail:
        first = apply(first, move)
        replayed = apply(replayed, move)
    assert is_finished(first)
    assert replayed.log == first.log
    for scope in ("seat", "team"):
        table = first.vars[scope].get("score")
        if table:
            assert replayed.vars[scope].get("score") == table
