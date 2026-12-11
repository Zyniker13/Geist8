"""auction nextTurn (decision 0048): a call routes the turn to a named seat.

Schieber Jass's push is a two-seat negotiation — forehand proposes, then
forehand's partner (seat+2) finalizes — which the adjacent seat advance cannot
express. A call's `nextTurn` expression overrides the advance.
"""

from parlorlab.engine import apply, is_finished, legal_moves, new_game


def _doc() -> dict:
    """A four-seat auction where a call routes the turn to a named seat."""
    return {
        "format": "parlor.ruleset/1",
        "id": "next-turn-test.standard",
        "game": "next-turn-test",
        "kind": "base",
        "version": "1.0.0",
        "engine": ">=1.0",
        "name": {"key": "game.ntt.name", "default": "Next Turn Test"},
        "summary": {"key": "game.ntt.summary", "default": "A nextTurn routing test rig."},
        "classification": {"pagat": "test", "objective": "test", "tags": ["test"]},
        "sources": [
            {"id": "test", "title": "test", "url": "https://example.com", "role": "primary"}
        ],
        "players": {"counts": [4], "default": 4, "teams": "none"},
        "deck": {"base": "french-52"},
        "orders": {"natural": ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]},
        "options": [],
        "rules": [{"id": "NTT-1.1", "text": {"key": "rule.ntt.1.1", "default": "Bid."}}],
        "zones": [
            {"id": "hand", "scope": "seat", "visibility": "owner"},
            {"id": "trick", "scope": "shared", "visibility": "public", "ordered": True},
            {"id": "taken", "scope": "seat", "visibility": "owner", "faceDown": True},
            {"id": "stock", "scope": "shared", "visibility": "public", "faceDown": True},
        ],
        "vars": {
            "declarer": {"scope": "deal", "type": "seat?", "initial": "null"},
            "finalized": {"scope": "deal", "type": "bool", "initial": "false"},
            "passed": {"scope": "seatDeal", "type": "bool", "initial": "false"},
        },
        "setup": {"dealerRotation": "left", "firstDealer": "random"},
        "phases": [
            {
                "id": "deal",
                "mechanic": "deal",
                "rule": "NTT-1.1",
                "params": {"packets": [{"to": "hand", "each": 5}, {"to": "stock", "count": 32}]},
            },
            {
                "id": "contract",
                "mechanic": "auction.rounds",
                "rule": "NTT-1.1",
                "params": {
                    "firstBidder": "left(dealer, 1)",
                    "rounds": [
                        {
                            "id": "push",
                            # The round ends once the partner has finalized.
                            "endWhen": "deal.finalized",
                            "calls": [
                                {
                                    "id": "propose",
                                    # Route the turn to the partner (seat+2).
                                    "nextTurn": "(seat + 2) % seats().count()",
                                    "sets": [{"set": "deal.declarer", "to": "seat"}],
                                },
                                {
                                    "id": "finalize",
                                    "sets": [
                                        {"set": "deal.declarer", "to": "seat"},
                                        {"set": "deal.finalized", "to": "true"},
                                    ],
                                },
                            ],
                        }
                    ],
                },
            },
        ],
        "end": {"check": "afterDeal", "when": "false", "rank": "none", "ties": "impossible"},
        "display": {"layout": "four-players"},
        "ai": {"profile": "random", "params": {}},
    }


def _to_contract(st):
    guard = 0
    while st.phase_index == 0 and not is_finished(st) and guard < 20:
        st = apply(st, legal_moves(st)[0])
        guard += 1
    return st


def test_next_turn_routes_to_the_partner():
    """After forehand's propose, the turn is the partner (seat+2), not the next
    seat — the push's two-seat negotiation."""
    doc = _doc()
    st = _to_contract(new_game(doc, seed=1))
    ms = legal_moves(st)
    proposes = [m for m in ms if m.get("call") == "propose"]
    assert proposes, "no propose move offered"
    first = proposes[0]
    st = apply(st, first)
    # The turn is now the partner: the only legal move is finalize.
    ms2 = legal_moves(st)
    calls2 = {m.get("call") for m in ms2 if m.get("call") != "skip"}
    assert "finalize" in calls2, f"expected finalize after the push, got {calls2}"
    # The acting seat is the partner (forehand's seat + 2).
    acting = {m["seat"] for m in ms2 if m.get("call") == "finalize"}
    assert (first["seat"] + 2) % 4 in acting


def test_finalize_closes_the_round():
    """The partner's finalize call (endWhen deal.finalized) ends the auction:
    the log shows forehand propose then partner finalize, and the deal cycle
    moves on (the mech's auction state is reset)."""
    doc = _doc()
    st = _to_contract(new_game(doc, seed=2))
    propose = next(m for m in legal_moves(st) if m.get("call") == "propose")
    st = apply(st, propose)
    finalize = next(m for m in legal_moves(st) if m.get("call") == "finalize")
    st = apply(st, finalize)
    # The push: forehand proposed, the partner (seat+2) finalized.
    calls = [(e["seat"], e["call"]) for e in st.log if e.get("event") == "call"]
    assert "propose" in [c for _s, c in calls], calls
    assert "finalize" in [c for _s, c in calls], calls
    propose_seat = next(s for s, c in calls if c == "propose")
    finalize_seat = next(s for s, c in calls if c == "finalize")
    assert finalize_seat == (propose_seat + 2) % 4, (
        f"the partner should finalize: propose seat {propose_seat}, finalize seat {finalize_seat}"
    )
