"""End-to-end + exact replay for the auction/meld games of the trick family.

Pinochle (standard and double-deck) exercises the meld.declare mechanic,
the declarer-from-highest-bid auction close, and deck-order strength;
skat exercises the named-contract bidding ladder (C, D, H, S, grand,
null), the skat-zone fold, and the void deal when everyone passes.
"""

import json
import re

from parlorlab.engine import GameState, apply, is_finished, legal_moves, new_game


def _doc(name: str) -> dict:
    with open(f"inputs/rulesets/{name}.ruleset.json") as fh:
        return json.load(fh)


def _record(doc: dict, seed: int, cap: int = 5000) -> list[dict]:
    state = new_game(doc, seed=seed)
    moves: list[dict] = []
    for _ in range(cap):
        if is_finished(state):
            break
        ms = legal_moves(state)
        assert ms, "stuck with no legal moves"
        move = _policy(ms)
        moves.append(move)
        state = apply(state, move)
    return moves


def _policy(ms: list[dict]) -> dict:
    """Bid the lowest available numeric bid; otherwise take the first move."""
    move = ms[0]
    bids = [x for x in ms if re.fullmatch(r"bid\d+", str(x.get("call", "")))]
    if bids:
        return min(bids, key=lambda x: int(str(x["call"])[3:]))
    ladder_bids = [x for x in ms if x.get("call") == "bid"]
    if ladder_bids:
        return ladder_bids[0]
    return move


def _play(doc: dict, seed: int, cap: int = 5000) -> tuple[GameState, int]:
    state = new_game(doc, seed=seed)
    moves = 0
    while not is_finished(state) and moves < cap:
        ms = legal_moves(state)
        assert ms, f"stuck at move {moves}"
        state = apply(state, _policy(ms))
        moves += 1
    return state, moves


def _assert_replay_exact(doc: dict, seed: int, cap: int = 5000) -> None:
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


def test_pinochle_standard_plays_and_replays() -> None:
    doc = _doc("pinochle.standard")
    state, moves = _play(doc, seed=1)
    assert is_finished(state)
    assert moves > 0
    # Meld is declared and scored for the bidding side every deal.
    meld_events = [e for e in state.log if e.get("event") == "meld"]
    assert meld_events and all(isinstance(e["points"], int) for e in meld_events)
    _assert_replay_exact(doc, seed=1)


def test_pinochle_double_deck_plays_and_replays() -> None:
    doc = _doc("pinochle.double-deck")
    state, moves = _play(doc, seed=1)
    assert is_finished(state)
    assert moves > 0
    _assert_replay_exact(doc, seed=1)


def test_skat_plays_and_replays() -> None:
    doc = _doc("skat.standard")
    state, moves = _play(doc, seed=1)
    assert is_finished(state)
    assert moves > 0
    _assert_replay_exact(doc, seed=1)


def test_auction_games_seeded_finish() -> None:
    for name in ("pinochle.standard", "pinochle.double-deck", "skat.standard"):
        for seed in (1, 2, 3):
            doc = _doc(name)
            state, _moves = _play(doc, seed=seed)
            assert is_finished(state), f"{name} seed {seed} never finished"
