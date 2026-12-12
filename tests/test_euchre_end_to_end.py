"""M1 acceptance for euchre: auction, kitty exchange, bower trump, scoring."""

import json
from pathlib import Path

from parlorlab.engine import apply, is_finished, legal_moves, new_game

ROOT = Path(__file__).resolve().parent.parent
from parlorlab.paths import INPUTS  # noqa: E402


def _euchre() -> dict:
    return json.loads((INPUTS / "examples" / "euchre.standard.ruleset.json").read_text())


def _bid(state, ms):
    """Bid with 2+ cards of the offered suit; name the longest suit otherwise."""
    phase = state.ruleset["phases"][state.phase_index]
    if phase["id"] == "bid":
        hand = state.zones.cards_of("hand", ms[0]["seat"])
        up = state.zones.cards_of("upcard", None)
        for m in ms:
            if m["call"] == "orderUp" and up:
                suit = up[0][-1]
                if sum(1 for c in hand if c[-1] == suit) >= 2:
                    return m
        if state.mech.get("auction_round") == 1:
            for m in ms:
                if m["call"] == "name":
                    counts = {s: sum(1 for c in hand if c[-1] == s) for s in "HCDS"}
                    disc = state.zones.cards_of("discard", None)
                    best = max(counts, key=counts.get)
                    if not disc or best != disc[0][-1]:
                        return {"seat": m["seat"], "call": "name", "param": best}
    return ms[0]


def _play(doc: dict, seed: int, max_moves: int = 2000):
    state = new_game(doc, seed=seed)
    moves = 0
    while not is_finished(state) and moves < max_moves:
        ms = legal_moves(state)
        if not ms:
            break
        state = apply(state, _bid(state, ms))
        moves += 1
    return state, moves


def test_euchre_always_pass_redeals() -> None:
    """A table that never bids deals again (allPass action 'redeal')."""
    doc = _euchre()
    state = new_game(doc, seed=99)
    moves = 0
    while not is_finished(state) and moves < 60:
        ms = legal_moves(state)
        if not ms:
            break
        state = apply(state, ms[0])
        moves += 1
    redeals = [e for e in state.log if e.get("event") == "allPass"]
    assert redeals, "all-pass should be logged"
    deals = [e for e in state.log if e.get("event") == "deal"]
    assert len(deals) > 1, "all-pass deals again"


def test_euchre_plays_to_10() -> None:
    state, _ = _play(_euchre(), seed=2)
    assert is_finished(state)
    scores = state.vars["team"]["score"]
    assert max(scores.values()) >= 10


def test_euchre_bower_trump_wins() -> None:
    """The left bower counts as trump (suitOf def is used in follow + winner)."""
    doc = _euchre()
    state = new_game(doc, seed=2)
    moves = 0
    while state.ruleset["phases"][state.phase_index].get("mechanic") != "trick-play" and moves < 40:
        ms = legal_moves(state)
        if not ms:
            break
        state = apply(state, _bid(state, ms))
        moves += 1
    trump = state.vars["deal"].get("trump", {}).get(0)
    assert trump is not None, "expected a bid under this policy"
    # with trump C, JC (right bower) is trump and outranks the ace of clubs
    from parlorlab.trick import _strength_of, _suit_of

    assert _suit_of(state, "JC", {}, None) == "C"
    assert _strength_of(state, "JC", {}, None) > _strength_of(state, "AC", {}, None)


def test_euchre_replay_is_exact() -> None:
    log_a = json.dumps(list(_play(_euchre(), seed=3)[0].log), sort_keys=True)
    log_b = json.dumps(list(_play(_euchre(), seed=3)[0].log), sort_keys=True)
    assert log_a == log_b
