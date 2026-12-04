"""Out-of-turn auction calls (proposal: anyTime) — test-first RED.

Decision 0006: Coinche's coinche is said out of turn while the auction is
open and ends the bidding except for a surcoinche reply. The smallest
engine change is an optional `anyTime` block on `auction.rounds` params:
its calls are offered to EVERY seat (gated by `allowed` with `seat`
bound), run their `sets` without advancing the rotation, and close the
auction when `closes` holds (or jump to the `after` round).

These tests pin the four behaviours a Coinche ruleset needs:
1. an anyTime call is legal for a non-turn seat while a bid stands;
2. saying it does not advance the auction's turn rotation;
3. `closes` ends the auction phase when it holds;
4. `after` opens the named round instead (the surcoinche reply round).
"""

from __future__ import annotations

import parlorlab.engine  # noqa: F401 — registers mechanics before trick import
from parlorlab.engine import apply, legal_moves, new_game
from parlorlab.load import load_ruleset


def _coinche_doc():
    """The M8 Coinche draft: turn-based bids plus the anyTime coinche."""
    return load_ruleset("proposed-rulesets/0006/coinche.ruleset.json")


def _bid_move(ms):
    for m in ms:
        if str(m.get("call", "")).startswith("bid"):
            return m
    return None


def test_non_turn_seat_may_say_coinche():
    doc = _coinche_doc()
    st = new_game(doc, seed=1)
    # Drive the turn-based bidding until a bid stands.
    bid = None
    for _ in range(40):
        ms = legal_moves(st)
        bid = _bid_move(ms)
        if bid is not None:
            st = apply(st, bid)
            break
        st = apply(st, ms[0])
    assert bid is not None, "auction should produce a bid within 40 moves"
    # After the bid, the coinche is legal for SOME seat (any opposing seat),
    # possibly alongside the turn seat's own moves.
    ms = legal_moves(st)
    coinche_moves = [m for m in ms if m.get("call") == "coinche"]
    assert coinche_moves, f"coinche must be legal once a bid stands; moves={ms}"
    # And the mover may be a seat whose turn it is not.
    turn = st.mech.get("auction_turn")
    assert any(m["seat"] != turn for m in coinche_moves) or len(coinche_moves) > 1


def test_coinche_does_not_advance_the_rotation():
    doc = _coinche_doc()
    st = new_game(doc, seed=1)
    for _ in range(40):
        ms = legal_moves(st)
        bid = _bid_move(ms)
        if bid is not None:
            st = apply(st, bid)
            break
        st = apply(st, ms[0])
    turn_before = st.mech.get("auction_turn")
    coinche = next(m for m in legal_moves(st) if m.get("call") == "coinche")
    st = apply(st, coinche)
    assert st.mech.get("auction_turn") == turn_before, (
        "an anyTime call must not advance the turn rotation"
    )
    assert any(e.get("call") == "coinche" for e in st.log), "coinche logged"


def test_coinche_closes_the_auction():
    doc = _coinche_doc()
    st = new_game(doc, seed=1)
    for _ in range(40):
        ms = legal_moves(st)
        bid = _bid_move(ms)
        if bid is not None:
            st = apply(st, bid)
            break
        st = apply(st, ms[0])
    coinche = next(m for m in legal_moves(st) if m.get("call") == "coinche")
    st = apply(st, coinche)
    # `closes` holds → the auction closes (unless `after` opens a reply
    # round, which the doc sets to the surcoinche round; then the reply
    # round is current and the surcoinche is the only call).
    calls_now = {m.get("call") for m in legal_moves(st)}
    assert calls_now <= {"surcoinche", "skip"} or st.mech.get("auction_done"), (
        f"a coinche must end the bidding except for a surcoinche; got {calls_now}"
    )
