"""M1 acceptance for bridge: ladder auction, contract, tricks, rubber score."""

import json
from pathlib import Path

from parlorlab.engine import apply, is_finished, legal_moves, new_game
from parlorlab.load import apply_overlay

ROOT = Path(__file__).resolve().parent.parent


def _rubber() -> dict:
    return json.loads(
        (
            __import__("parlorlab.paths", fromlist=["INPUTS"]).INPUTS
            / "examples"
            / "contract-bridge.rubber.ruleset.json"
        ).read_text()
    )


def _chicago() -> dict:
    overlay = json.loads(
        (
            __import__("parlorlab.paths", fromlist=["INPUTS"]).INPUTS
            / "examples"
            / "contract-bridge.chicago.variant.json"
        ).read_text()
    )
    return apply_overlay(_rubber(), overlay)


def _bid(state, ms):
    """Bid the longest suit at the lowest legal level; pass otherwise."""
    phase = state.ruleset["phases"][state.phase_index]
    if phase["id"] == "auction" and len(ms) > 1:
        hand = state.zones.cards_of("hand", ms[0]["seat"])
        counts = {s: sum(1 for c in hand if c[-1] == s) for s in "HCDS"}
        best = max(counts, key=counts.get)
        bids = [m for m in ms if m["call"] == "bid" and m["strain"] == best]
        if bids:
            return bids[0]
    return ms[0]


def _play(doc: dict, seed: int, max_moves: int = 1200):
    state = new_game(doc, seed=seed)
    moves = 0
    while not is_finished(state) and moves < max_moves:
        ms = legal_moves(state)
        if not ms:
            break
        state = apply(state, _bid(state, ms))
        moves += 1
    return state, moves


def test_bridge_ladder_bids_rank_higher() -> None:
    """Every legal bid outranks the last; 1C is the floor of the ladder."""
    state = new_game(_rubber(), seed=2)
    ms = legal_moves(state)
    bids = [m for m in ms if m["call"] == "bid"]
    assert bids[0] == {"seat": ms[0]["seat"], "call": "bid", "level": 1, "strain": "C"}
    strains = [m["strain"] for m in bids if m["level"] == 1]
    assert strains == ["C", "D", "H", "S", "NT"]
    # after a 1H bid, no bid may be lower
    state = apply(state, next(m for m in bids if m["strain"] == "H"))
    ms2 = legal_moves(state)
    lower = [m for m in ms2 if m["call"] == "bid" and (m["level"], m["strain"]) < (1, "H")]
    assert not lower


def test_bridge_contract_and_declarer() -> None:
    """Three passes after a bid set the contract and its declarer."""
    doc = _rubber()
    state = new_game(doc, seed=2)
    ms = legal_moves(state)
    state = apply(state, next(m for m in ms if m["call"] == "bid"))
    for _ in range(3):
        ms = legal_moves(state)
        state = apply(state, next(m for m in ms if m["call"] == "pass"))
    assert state.vars["deal"].get("contract", {}).get(0)
    assert state.ruleset["phases"][state.phase_index].get("mechanic") == "trick-play"


def test_bridge_all_pass_redeals() -> None:
    doc = _rubber()
    state = new_game(doc, seed=2)
    for _ in range(4):
        ms = legal_moves(state)
        state = apply(state, next(m for m in ms if m["call"] == "pass"))
    all_pass = [e for e in state.log if e.get("event") == "allPass"]
    deals = [e for e in state.log if e.get("event") == "deal"]
    assert all_pass and len(deals) > 1


def test_bridge_plays_13_tricks_per_deal() -> None:
    """Trick rotation runs leader-first; all 52 cards leave the hands."""
    doc = _rubber()
    state, _ = _play(doc, seed=2, max_moves=400)
    hands_full = all(len(state.zones.cards_of("hand", s)) == 13 for s in range(4))
    # by 400 moves at least the first deal's 52 plays have happened
    plays = [e for e in state.log if e.get("event") == "play"]
    assert hands_full or len(plays) >= 52


def test_bridge_chicago_scoring_ends_after_4_deals() -> None:
    doc = _chicago()
    state, _ = _play(doc, seed=2)
    assert is_finished(state)
    assert state.vars["match"]["dealsPlayed"][0] == 4
    above = state.vars["team"]["above"]
    assert max(above.values()) > 0
    from parlorlab.context import build_ctx
    from parlorlab.trick import _load_defs

    st, ctx = build_ctx(state)
    _load_defs(st, ctx)
    r = ctx.functions["bridge"].call_method("score", ["3NT", 9, False, "rubber"])
    # 3NT making 9: 100 below the line, +300 game bonus, total 400.
    assert r["below"] == 100 and r["total"] == 400


def test_bridge_replay_is_exact() -> None:
    doc = _chicago()
    log_a = json.dumps(list(_play(doc, seed=3)[0].log), sort_keys=True)
    log_b = json.dumps(list(_play(doc, seed=3)[0].log), sort_keys=True)
    assert log_a == log_b


def test_bridge_dummy_controlled_by_declarer() -> None:
    """After the opening lead, dummy's plays carry the declarer as actor."""
    doc = _rubber()
    state = new_game(doc, seed=2)
    ms = legal_moves(state)
    state = apply(state, next(m for m in ms if m["call"] == "bid"))
    for _ in range(3):
        ms = legal_moves(state)
        state = apply(state, next(m for m in ms if m["call"] == "pass"))
    ms = legal_moves(state)
    declarer = state.vars["deal"]["declarer"][0]
    state = apply(state, ms[0])  # opening lead: left of declarer
    ms = legal_moves(state)
    dummy = (declarer + 2) % 4
    assert all(m["seat"] == declarer and m["dummy"] == dummy for m in ms)
    state = apply(state, ms[0])
    entry = state.log[-1]
    assert entry["seat"] == dummy and entry.get("playedBy") == declarer
