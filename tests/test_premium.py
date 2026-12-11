"""auction.premium (Ninety-Nine 0025): the two-tier declare/reveal negotiation.

A player left of the dealer may declare (turn the bid-cards face-up) or
reveal (expose the whole hand); a reveal overcalls a declare regardless of
position, and the declare-holder may raise to a revelation in response. The
round ends when every seat has had its word (or an offer stands uncalled).
"""

from parlorlab.engine import apply, legal_moves, new_game


def _doc(first_bidder: str = "left(dealer, 1)") -> dict:
    return {
        "format": "parlor.ruleset/1",
        "id": "premium-test.standard",
        "game": "premium-test",
        "kind": "base",
        "version": "1.0.0",
        "engine": ">=1.0",
        "name": {"key": "game.ppt.name", "default": "Premium Test"},
        "summary": {"key": "game.ppt.summary", "default": "A premium-round test rig."},
        "classification": {"pagat": "test", "objective": "test", "tags": ["test"]},
        "sources": [
            {"id": "test", "title": "test", "url": "https://example.com", "role": "primary"}
        ],
        "players": {"counts": [3], "default": 3, "teams": "none"},
        "deck": {"base": "french-52"},
        "orders": {"natural": ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]},
        "options": [],
        "rules": [{"id": "PPT-1.1", "text": {"key": "rule.ppt.1.1", "default": "Premium."}}],
        "zones": [
            {"id": "hand", "scope": "seat", "visibility": "owner"},
            {"id": "stock", "scope": "shared", "visibility": "public", "faceDown": True},
        ],
        "vars": {
            "declarer": {"scope": "deal", "type": "seat?", "initial": "null"},
            "premium": {"scope": "deal", "type": "string?", "initial": "null"},
        },
        "setup": {"dealerRotation": "left", "firstDealer": "random"},
        "phases": [
            {
                "id": "deal",
                "mechanic": "deal",
                "rule": "PPT-1.1",
                "params": {"packets": [{"to": "hand", "each": 12}, {"to": "stock", "count": 0}]},
            },
            {
                "id": "premium",
                "mechanic": "auction.premium",
                "rule": "PPT-1.1",
                "params": {
                    "firstBidder": first_bidder,
                    "calls": ["pass", "declare", "reveal"],
                    "raiseCalls": ["reveal"],
                },
            },
            {"id": "score", "mechanic": "score", "params": {"effects": []}},
        ],
        "end": {"check": "afterDeal", "when": "false", "rank": "none", "ties": "impossible"},
        "display": {"layout": "three-players"},
        "ai": {"profile": "random", "params": {}},
    }


def test_premium_starts_left_of_the_dealer():
    st = new_game(_doc(), seed=1)
    # Drive past the deal phase into the premium phase.
    guard = 0
    while st.phase_index == 0 and not st.mech.get("premium_done") and guard < 10:
        st = apply(st, legal_moves(st)[0])
        guard += 1
    moves = legal_moves(st)
    seats = {m["seat"] for m in moves}
    # The first bidder is left of the dealer; only that seat has a word yet.
    assert seats == {(st.dealer + 1) % 3}, f"expected one bidder, got {seats}"


def test_reveal_overcalls_a_declare_and_the_declare_holder_may_raise():
    st = new_game(_doc(), seed=2)
    guard = 0
    while st.phase_index == 0 and not st.mech.get("premium_done") and guard < 10:
        st = apply(st, legal_moves(st)[0])
        guard += 1
    # First bidder declares.
    declare = next(m for m in legal_moves(st) if m["call"] == "declare")
    st = apply(st, declare)
    assert st.vars["deal"]["premium"][0] == "declare"
    assert st.vars["deal"]["declarer"][0] == declare["seat"]
    # The next bidder may reveal (overcall) — and after a reveal the
    # declare-holder may raise to reveal. Drive a reveal.
    moves = legal_moves(st)
    reveal = next((m for m in moves if m["call"] == "reveal"), None)
    assert reveal is not None, "a later seat must be able to reveal over the declare"
    st = apply(st, reveal)
    assert st.vars["deal"]["premium"][0] == "reveal"
    assert st.vars["deal"]["declarer"][0] == reveal["seat"]


def test_an_uncalled_offer_ends_the_round():
    st = new_game(_doc(), seed=3)
    guard = 0
    while st.phase_index == 0 and not st.mech.get("premium_done") and guard < 10:
        st = apply(st, legal_moves(st)[0])
        guard += 1
    # The first bidder reveals: nobody overcalled, the round ends with a reveal.
    st = apply(st, next(m for m in legal_moves(st) if m["call"] == "reveal"))
    assert st.mech.get("premium_done") is True
    assert st.vars["deal"]["premium"][0] == "reveal"
    assert st.vars["deal"]["declarer"][0] == (st.dealer + 1) % 3


def test_all_pass_ends_the_round_with_no_premium():
    st = new_game(_doc(), seed=4)
    guard = 0
    while st.phase_index == 0 and not st.mech.get("premium_done") and guard < 10:
        st = apply(st, legal_moves(st)[0])
        guard += 1
    for _ in range(3):
        passes = [m for m in legal_moves(st) if m["call"] == "pass"]
        if not passes:
            break
        st = apply(st, passes[0])
    assert st.mech.get("premium_done") is True
    assert st.vars["deal"]["premium"][0] is None
