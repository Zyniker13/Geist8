"""pile.adding (decision 0026): the Ninety-Nine adding game's running pile."""

from parlorlab.engine import apply, legal_moves, new_game


def _doc() -> dict:
    return {
        "format": "parlor.ruleset/1",
        "id": "adding-test.standard",
        "game": "adding-test",
        "kind": "base",
        "version": "1.0.0",
        "engine": ">=1.0",
        "name": {"key": "game.at.name", "default": "Adding Test"},
        "summary": {"key": "game.at.summary", "default": "An adding-game test rig."},
        "classification": {"pagat": "test", "objective": "test", "tags": ["test"]},
        "sources": [
            {"id": "test", "title": "test", "url": "https://example.com", "role": "primary"}
        ],
        "players": {"counts": [4], "default": 4, "teams": "none"},
        "deck": {"base": "french-52"},
        "orders": {"natural": ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]},
        "options": [],
        "rules": [{"id": "AT-1.1", "text": {"key": "rule.at.1.1", "default": "Add."}}],
        "zones": [
            {"id": "hand", "scope": "seat", "visibility": "owner"},
            {"id": "stock", "scope": "shared", "visibility": "public", "faceDown": True},
            {"id": "pile", "scope": "shared", "visibility": "public"},
        ],
        "vars": {
            "pennies": {"scope": "seatMatch", "type": "int", "initial": "5"},
        },
        "setup": {"dealerRotation": "left", "firstDealer": "random"},
        "phases": [
            {
                "id": "deal",
                "mechanic": "deal",
                "rule": "AT-1.1",
                "params": {"packets": [{"to": "hand", "each": 3}, {"to": "stock", "count": 40}]},
            },
            {
                "id": "add",
                "mechanic": "pile.adding",
                "rule": "AT-1.1",
                "params": {},
            },
            {"id": "score", "mechanic": "score", "params": {"effects": []}},
        ],
        "end": {"check": "afterDeal", "when": "false", "rank": "none", "ties": "impossible"},
        "display": {"layout": "four-players"},
        "ai": {"profile": "random", "params": {}},
    }


def _to_add(st):
    guard = 0
    while st.phase_index == 0 and guard < 10:
        st = apply(st, legal_moves(st)[0])
        guard += 1
    return st


def test_first_turn_is_left_of_the_dealer():
    st = _to_add(new_game(_doc(), seed=1))
    moves = legal_moves(st)
    assert moves, "no moves offered"
    assert all(m["seat"] == (st.dealer + 1) % 4 for m in moves)


def test_plain_card_adds_its_pip_value():
    from parlorlab.adding import _choices

    # A plain card's contribution is its pip value at the current total.
    assert _choices("5H", 10) == [15]
    assert _choices("7D", 0) == [7]
    # And playing it moves the pile's total by exactly that.
    st = _to_add(new_game(_doc(), seed=2))
    five = [m for m in legal_moves(st) if m["play"][0] == "5"]
    if five:
        m = five[0]
        st2 = apply(st, m)
        assert st2.mech["pile"]["total"] == int(m["total"])


def test_ten_can_reduce_the_total():
    from parlorlab.adding import _choices

    assert _choices("10H", 20) == [30, 10]
    assert _choices("10H", 5) == [15]  # 5-10 = -5 is below 0, so only +10


def test_king_sets_the_total_to_99():
    from parlorlab.adding import _choices

    assert _choices("KH", 40) == [99]


def test_nine_and_four_leave_the_total_unchanged():
    from parlorlab.adding import _choices

    assert _choices("9H", 40) == [40]
    assert _choices("4H", 40) == [40]


def test_four_reverses_the_direction():
    st = _to_add(new_game(_doc(), seed=4))
    four = [m for m in legal_moves(st) if m["play"][0] == "4"]
    if not four:
        return  # the starting seat may not hold a four; the choice test covers it
    st2 = apply(st, four[0])
    assert st2.mech["pile"]["direction"] == -1


def test_lay_down_costs_a_penny():
    from parlorlab.state import replace as _rep

    st = _to_add(new_game(_doc(), seed=5))
    # At 99 the K (sets 99), 4/9 (unchanged) and 10 (−10) stay playable, so a
    # lay-down needs a hand with none of those: only low cards, all of which
    # would exceed 99. Replace the starting seat's hand with 2H/3H/5H.
    turn = st.mech["pile"]["turn"]
    zones = st.zones.put(
        "hand", turn, type(st.zones.get("hand", turn))(("2H", "3H", "5H"), (True, True, True))
    )
    pile = dict(st.mech["pile"])
    pile["total"] = 99
    st = _rep(st, zones=zones, mech={**st.mech, "pile": pile})
    moves = legal_moves(st)
    lay = [m for m in moves if m.get("layDown")]
    assert lay and all(m.get("layDown") for m in moves)
    seat = lay[0]["seat"]
    before = st.vars["seat"]["pennies"][seat]
    st2 = apply(st, lay[0])
    assert st2.vars["seat"]["pennies"][seat] == before - 1
