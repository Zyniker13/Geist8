"""The game-log file format round-trips: write, read, replay."""

import json

from parlorlab.engine import apply, is_finished, legal_moves, new_game
from parlorlab.gamelog import read_log, replay, to_json, write_log
from parlorlab.state import GameState


def _record(doc: dict, path: str, seed: int) -> tuple[GameState, dict]:
    state = new_game(doc, seed=seed)
    moves: list[dict] = []
    while not is_finished(state):
        ms = legal_moves(state)
        assert ms
        state = apply(state, ms[0])
        moves.append(ms[0])
    rec = to_json(state, moves, path, seed)
    return state, rec


def test_log_round_trip(tmp_path) -> None:
    doc = json.load(open("inputs/examples/hearts.standard.ruleset.json"))
    state, rec = _record(doc, "inputs/examples/hearts.standard.ruleset.json", 7)
    p = tmp_path / "game.json"
    write_log(p, rec)
    back = read_log(p)
    assert back["seed"] == 7
    assert back["format"] == "parlorlab.game-log/1"
    assert len(back["moves"]) == len(rec["moves"])


def test_log_replay_exact(tmp_path) -> None:
    doc = json.load(open("inputs/examples/euchre.standard.ruleset.json"))
    state = new_game(doc, seed=2)

    def bid(st, ms):  # an always-pass table legitimately redeals forever
        if not all("call" in m for m in ms):
            return ms[0]
        hand = st.zones.cards_of("hand", ms[0]["seat"])
        up = st.zones.cards_of("upcard", None)
        for m in ms:
            if m["call"] == "orderUp" and up:
                suit = up[0][-1]
                if sum(1 for c in hand if c[-1] == suit) >= 2:
                    return m
        if st.mech.get("auction_round") == 1:
            for m in ms:
                if m["call"] == "name":
                    counts = {s: sum(1 for c in hand if c[-1] == s) for s in "HCDS"}
                    disc = st.zones.cards_of("discard", None)
                    best = max(counts, key=counts.get)
                    if not disc or best != disc[0][-1]:
                        return {"seat": m["seat"], "call": "name", "param": best}
        return ms[0]

    moves = []
    while not is_finished(state):
        ms = legal_moves(state)
        assert ms
        move = bid(state, ms)
        state = apply(state, move)
        moves.append(move)
    rec = to_json(state, moves, "inputs/examples/euchre.standard.ruleset.json", 2)
    p = tmp_path / "game.json"
    write_log(p, rec)
    replayed = replay(read_log(p), ruleset_dir=".")
    assert is_finished(replayed)
    assert replayed.vars["team"]["score"] == state.vars["team"]["score"]
    assert replayed.log == state.log


def test_log_replay_overlay(tmp_path) -> None:
    base = json.load(open("inputs/examples/contract-bridge.rubber.ruleset.json"))
    overlay = json.load(open("inputs/examples/contract-bridge.chicago.variant.json"))
    from parlorlab.load import apply_overlay

    state = new_game(apply_overlay(base, overlay), seed=3)

    def bid(st, ms):  # an all-pass table legitimately redeals forever
        if not all("call" in m for m in ms):
            return ms[0]
        hand = st.zones.cards_of("hand", ms[0]["seat"])
        counts = {s: sum(1 for c in hand if c[-1] == s) for s in "HCDS"}
        best = max(counts, key=counts.get)
        bids = [m for m in ms if m["call"] == "bid" and m["strain"] == best]
        return bids[0] if bids else ms[0]

    moves: list[dict] = []
    while not is_finished(state):
        ms = legal_moves(state)
        assert ms
        move = bid(state, ms)
        state = apply(state, move)
        moves.append(move)
    rec = to_json(
        state,
        moves,
        "inputs/examples/contract-bridge.rubber.ruleset.json",
        3,
        "inputs/examples/contract-bridge.chicago.variant.json",
    )
    p = tmp_path / "game.json"
    write_log(p, rec)
    replayed = replay(read_log(p), ruleset_dir=".")
    assert replayed.vars["match"]["dealsPlayed"] == {0: 4}
    assert replayed.log == state.log


def test_log_replay_rejects_bad_move(tmp_path) -> None:
    doc = json.load(open("inputs/examples/hearts.standard.ruleset.json"))
    _, rec = _record(doc, "inputs/examples/hearts.standard.ruleset.json", 5)
    rec["moves"][0]["play"] = "ZZ"
    p = tmp_path / "game.json"
    write_log(p, rec)
    try:
        replay(read_log(p), ruleset_dir=".")
    except ValueError:
        pass
    else:
        raise AssertionError("replay accepted an illegal move")
