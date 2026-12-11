"""draw.turn declare (Thirty-One 0027): the immediate declare-31."""

from parlorlab.engine import apply, legal_moves, new_game


def _doc() -> dict:
    """A 3-seat draw.turn rig with a declare-31 option and a hand-value def."""
    return {
        "format": "parlor.ruleset/1",
        "id": "declare-test.standard",
        "game": "declare-test",
        "kind": "base",
        "version": "1.0.0",
        "engine": ">=1.0",
        "name": {"key": "g", "default": "Declare Test"},
        "summary": {"key": "s", "default": "test"},
        "classification": {"pagat": "test", "objective": "test", "tags": ["test"]},
        "sources": [{"id": "t", "title": "t", "url": "https://example.com", "role": "primary"}],
        "players": {"counts": [3], "default": 3, "teams": "none"},
        "deck": {"base": "french-52"},
        "orders": {"natural": ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]},
        "options": [],
        "rules": [],
        "zones": [
            {"id": "layout", "scope": "seat", "visibility": "owner"},
            {"id": "stock", "scope": "shared", "visibility": "public", "faceDown": True},
            {"id": "discard", "scope": "shared", "visibility": "public"},
        ],
        "vars": {"score": {"scope": "seatMatch", "type": "int", "initial": "0"}},
        "defs": {
            # Thirty-One's card value: ace 11, court 10, else pip.
            "cardValue(c: card) -> int": (
                "c.rank == 'A' ? 11 : "
                "(c.rank == 'K' || c.rank == 'Q' || c.rank == 'J') ? 10 : "
                "rankIndex('natural', c.rank) + 1"
            ),
            "suitSum(s: seat, suit: suit) -> int": (
                "layout(s).filter(c, c.suit == suit).sum(c, cardValue(c))"
            ),
            "bestSuit(s: seat) -> int": (
                "[suitSum(s, 'H'), suitSum(s, 'C'), suitSum(s, 'D'), suitSum(s, 'S')].max(x, x)"
            ),
            # The best single suit of a three-card hand: three of one suit sum
            # all three; otherwise the highest single card (bestSuit already
            # picks the max single-suit sum, which for two/three suits is the
            # highest card of that suit).
            "handValue(s: seat) -> int": "bestSuit(s)",
        },
        "setup": {"dealerRotation": "left", "firstDealer": "random"},
        "phases": [
            {
                "id": "deal",
                "mechanic": "deal",
                "rule": "T",
                "params": {
                    "packets": [
                        {"to": "layout", "each": 3},
                        {"to": "stock", "count": 40, "faceDown": True},
                        {"to": "discard", "count": 1, "faceUp": True},
                    ]
                },
            },
            {
                "id": "play",
                "mechanic": "draw.turn",
                "rule": "T",
                "params": {
                    "knock": {"finalRound": True},
                    "declare": {"at": 31, "value": "handValue(seat)"},
                },
            },
            {"id": "score", "mechanic": "score", "rule": "T", "params": {"effects": []}},
        ],
        "end": {"check": "afterDeal", "when": "false", "rank": "none", "ties": "impossible"},
        "display": {"layout": "around-table"},
        "ai": {"profile": "random", "params": {}},
    }


def _to_play(st):
    guard = 0
    while st.phase_index == 0 and guard < 10:
        st = apply(st, legal_moves(st)[0])
        guard += 1
    return st


def test_declare_offered_only_at_31():
    st = _to_play(new_game(_doc(), seed=1))
    moves = legal_moves(st)
    # A fresh 3-card hand almost never totals 31, so no declare is offered.
    declares = [m for m in moves if m.get("call") == "declare"]
    from parlorlab.draw import _hand_value

    turn = st.mech["draw_turn"]
    val = _hand_value(st, turn, {"at": 31, "value": "handValue(seat)"})
    if val >= 31:
        assert declares, "a 31 hand must be offered the declare"
    else:
        assert not declares, "a sub-31 hand must not be offered the declare"


def test_declare_ends_the_deal_and_records_the_seat():
    st = _to_play(new_game(_doc(), seed=1))
    # Force a 31 hand for the turn seat: A + K + Q of one suit = 11+10+10 = 31.
    from parlorlab.state import replace as _rep

    turn = st.mech["draw_turn"]
    zones = st.zones.put(
        "layout", turn, type(st.zones.get("layout", turn))(("AH", "KH", "QH"), (True, True, True))
    )
    st = _rep(st, zones=zones)
    moves = legal_moves(st)
    declare = next((m for m in moves if m.get("call") == "declare"), None)
    assert declare is not None, "a 31 hand must offer the declare"
    st2 = apply(st, declare)
    assert st2.mech.get("draw_declared") is True
    assert st2.mech.get("draw_declared_seat") == turn
    # The deal ends: the phase advances (no more draw moves for this deal).
    assert not [m for m in legal_moves(st2) if m.get("drawFrom")]


def test_declare_is_single_shot():
    st = _to_play(new_game(_doc(), seed=2))
    from parlorlab.state import replace as _rep

    turn = st.mech["draw_turn"]
    zones = st.zones.put(
        "layout", turn, type(st.zones.get("layout", turn))(("AH", "KH", "QH"), (True, True, True))
    )
    st = _rep(st, zones=zones)
    declare = next(m for m in legal_moves(st) if m.get("call") == "declare")
    st = apply(st, declare)
    # After the declare the deal is over: no further declare for this seat.
    assert not [m for m in legal_moves(st) if m.get("call") == "declare"]
