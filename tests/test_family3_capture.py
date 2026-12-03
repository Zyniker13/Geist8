"""End-to-end + exact replay for the fishing/capture family.

Scopa and cassino run the fishing.capture loop: play one card face up,
capture a single face-up card of equal value or a set whose values sum to
it, sweep when the table empties, refill the hands from the stock when
every hand is empty, and collect leftover table cards at the end of the
deal. The score phase adds sweep, cards, coins and special-card points;
the match ends at the target score. Each plays 100 seeded games to a
finish under a first-legal-move policy, conserves every card, and
replays exactly.
"""

import json

from parlorlab.engine import GameState, apply, is_finished, legal_moves, new_game

_CASES = [
    ("scopa.standard", 500, 40),
    ("cassino.standard", 500, 52),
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


def _assert_replay_exact(doc: dict, seed: int, cap: int, deck: int) -> None:
    state, _moves = _play(doc, seed, cap)
    assert is_finished(state)
    zones = ("hand", "table", "stock", "pile")
    total = sum(
        len(state.zones.cards_of(z, s)) for z in zones for s in range(state.num_seats)
    ) + len(state.zones.cards_of("stock", None))
    assert total == deck, f"{total} cards in play, deck has {deck}"
    replayed = new_game(doc, seed=seed)
    for move in _record(doc, seed, cap):
        replayed = apply(replayed, move)
    assert is_finished(replayed)
    assert replayed.log == state.log
    table = state.vars["seat"].get("score")
    if table:
        assert replayed.vars["seat"].get("score") == table


def test_scopa_hundred_games_finish() -> None:
    doc = _doc("scopa.standard")
    for seed in range(1, 101):
        state, _moves = _play(doc, seed, 500)
        assert is_finished(state), f"scopa seed {seed} did not finish"


def test_cassino_hundred_games_finish() -> None:
    doc = _doc("cassino.standard")
    for seed in range(1, 101):
        state, _moves = _play(doc, seed, 500)
        assert is_finished(state), f"cassino seed {seed} did not finish"


def test_family3_replay_exact() -> None:
    for name, cap, deck in _CASES:
        _assert_replay_exact(_doc(name), seed=1, cap=cap, deck=deck)
        _assert_replay_exact(_doc(name), seed=7, cap=cap, deck=deck)
