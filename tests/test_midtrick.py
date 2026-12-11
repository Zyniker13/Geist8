"""trick-play midTrick (Brisca 0009): out-of-turn actions during a trick.

Two call kinds, both offered to ANY seat whose `allowed` holds while a trick
is being played (not only on the acting seat's turn):

- `exchange`: a card swap — the seat's `give` cards leave its hand for a
  zone and its `take` cards come back (the seven-of-trumps exchange). The
  move effect's `where(c, expr)` selector names the cards.
- `force` (the arrastre): a call that forces every seat that has not yet
  played in the current trick to play a card matching `forceExpr` (their
  best trump, or best card if void), pausing the turn until they do.
"""

from parlorlab.engine import apply, legal_moves, new_game


def _doc() -> dict:
    return {
        "format": "parlor.ruleset/1",
        "id": "midtrick-test.standard",
        "game": "midtrick-test",
        "kind": "base",
        "version": "1.0.0",
        "engine": ">=1.0",
        "name": {"key": "g", "default": "MidTrick Test"},
        "summary": {"key": "s", "default": "test"},
        "classification": {"pagat": "test", "objective": "test", "tags": ["test"]},
        "sources": [{"id": "t", "title": "t", "url": "https://example.com", "role": "primary"}],
        "players": {"counts": [4], "default": 4, "teams": "none"},
        "deck": {"base": "french-52"},
        "orders": {"natural": ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]},
        "options": [],
        "rules": [],
        "zones": [
            {"id": "hand", "scope": "seat", "visibility": "owner"},
            {"id": "stock", "scope": "shared", "visibility": "public", "faceDown": True},
            {"id": "trick", "scope": "shared", "visibility": "public", "ordered": True},
            {"id": "taken", "scope": "seat", "visibility": "owner", "faceDown": True},
            {"id": "trumpCard", "scope": "shared", "visibility": "public"},
            {"id": "discard", "scope": "shared", "visibility": "public"},
        ],
        "vars": {
            "trump": {"scope": "deal", "type": "suit?", "initial": "null"},
            "tricksWon": {"scope": "seatDeal", "type": "int", "initial": "0"},
        },
        "defs": {
            "trumpSuit() -> suit": "lastDealt().suit",
            "strength(c: card) -> int": (
                "c.suit == trumpSuit() ? 100 + rankIndex('natural', c.rank) "
                ": rankIndex('natural', c.rank)"
            ),
        },
        "setup": {"dealerRotation": "left", "firstDealer": "random"},
        "phases": [
            {
                "id": "deal",
                "mechanic": "deal",
                "rule": "T",
                "params": {
                    "packets": [
                        {"to": "hand", "each": 3},
                        {"to": "stock", "count": 39, "faceDown": True},
                        {"to": "trumpCard", "count": 1, "faceUp": True},
                    ]
                },
            },
            {
                "id": "play",
                "mechanic": "trick-play",
                "rule": "T",
                "params": {
                    "tricks": "untilHandsEmpty",
                    "activeSeats": "seats()",
                    "trump": "trumpSuit()",
                    "strength": "strength",
                    "follow": {"mustFollow": False},
                    "firstLeader": "left(dealer, 1)",
                    "winner": "highestTrumpElseLedSuit",
                    "nextLeader": "winner",
                    "midTrick": {
                        "exchange": {
                            "allowed": (
                                "hand(seat).exists(c, c.suit == trumpSuit() && c.rank == '7')"
                            ),
                            "give": "where(c, c.suit == trumpSuit() && c.rank == '7')",
                            "take": "top(1)",
                            "from": "hand",
                            "to": "trumpCard",
                        },
                        "force": {
                            "allowed": (
                                "seat == left(dealer, 1) && "
                                "hand(seat).exists(c, c.suit == trumpSuit() && c.rank == 'A')"
                            ),
                            "forceExpr": "c.suit == trumpSuit()",
                        },
                    },
                    "onTrickEnd": [
                        {
                            "move": {
                                "from": "trick",
                                "to": "taken",
                                "toSeat": "trick.winner",
                                "cards": "all",
                            }
                        },
                        {"add": "deal.tricksWon[trick.winner]", "value": "1"},
                    ],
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


def test_exchange_is_offered_out_of_turn_when_the_condition_holds():
    st = _to_play(new_game(_doc(), seed=1))
    # Drive one card into the trick so a trick is being played.
    plays = [m for m in legal_moves(st) if "play" in m]
    st = apply(st, plays[0])
    moves = legal_moves(st)
    ex = [m for m in moves if m.get("call") == "exchange"]
    # The exchange is offered to a seat holding the 7 of trump, whether or
    # not it is their turn (out of turn).
    trump = st.mech.get("lastDealt", "")[-1] if st.mech.get("lastDealt") else None
    holder = next(
        (
            s
            for s in range(4)
            if any(str(c) == "7" + str(trump) for c in st.zones.cards_of("hand", s))
        ),
        None,
    )
    if holder is not None:
        assert any(m["seat"] == holder for m in ex), "the 7-holder must be offered the exchange"
    else:
        assert not ex, "no 7 of trump in any hand: no exchange offered"


def test_exchange_swaps_the_card_and_keeps_the_hand_size():
    st = _to_play(new_game(_doc(), seed=2))
    plays = [m for m in legal_moves(st) if "play" in m]
    st = apply(st, plays[0])
    moves = [m for m in legal_moves(st) if m.get("call") == "exchange"]
    if not moves:
        return  # no 7 of trump held; the swap is untestable on this seed
    m = moves[0]
    seat = m["seat"]
    before = len(st.zones.cards_of("hand", seat))
    st2 = apply(st, m)
    after = len(st2.zones.cards_of("hand", seat))
    assert after == before, f"hand size changed {before} -> {after}"
    # The 7 of trump left the hand.
    trump = st.mech["lastDealt"][-1]
    assert not any(str(c) == "7" + str(trump) for c in st2.zones.cards_of("hand", seat))


def test_force_offers_the_arrastre_to_the_ace_holder_on_their_lead():
    st = _to_play(new_game(_doc(), seed=3))
    # The arrastre is offered to the seat leading with the ace of trump,
    # only while a trick is being played (the first lead has no trick yet).
    moves = legal_moves(st)
    force = [m for m in moves if m.get("call") == "force"]
    trump = st.mech.get("lastDealt", "")[-1] if st.mech.get("lastDealt") else None
    leader = (st.dealer + 1) % 4
    leader_has_ace = trump and any(
        str(c) == "A" + str(trump) for c in st.zones.cards_of("hand", leader)
    )
    if leader_has_ace:
        assert any(m["seat"] == leader for m in force)
    else:
        assert not force


def test_force_is_not_offered_mid_trick_to_a_seat_without_the_ace():
    st = _to_play(new_game(_doc(), seed=4))
    plays = [m for m in legal_moves(st) if "play" in m]
    st = apply(st, plays[0])
    moves = legal_moves(st)
    force = [m for m in moves if m.get("call") == "force"]
    # The arrastre fires on the LEAD of the ace; mid-trick (a card already
    # played) it is not offered to a non-leading seat.
    assert not force, "force is a lead action, not a mid-trick call for others"


def test_arrastre_forces_the_remaining_seats_to_play_trump():
    """The arrastre's forced play: after a force call, every seat that has
    not yet played in the trick must play a card matching forceExpr (their
    trump), and may play a non-trump only when void of trump."""
    from parlorlab.state import replace as _rep

    st = _to_play(new_game(_doc(), seed=5))
    leader = (st.dealer + 1) % 4
    trump = st.mech["lastDealt"][-1]
    next_seat = (leader + 1) % 4
    # Two cards of a NON-trump suit (so the seat holds exactly one trump).
    off = "S" if trump != "S" else "H"
    off2 = "D" if off != "D" else "H"
    # Leader leads the ace of trump; the next seat holds one trump + two
    # off-suit cards.
    zones = st.zones.put(
        "hand",
        next_seat,
        type(st.zones.get("hand", next_seat))(
            ("5" + trump, "2" + off, "3" + off2), (True, True, True)
        ),
    )
    zones = zones.put(
        "hand",
        leader,
        type(zones.get("hand", leader))(("A" + trump, "2" + off, "3" + off2), (True, True, True)),
    )
    st = _rep(st, zones=zones)
    st = apply(st, next(m for m in legal_moves(st) if m.get("call") == "force"))
    st = apply(
        st,
        next(
            m
            for m in legal_moves(st)
            if "play" in m and m["seat"] == leader and str(m["play"]) == "A" + trump
        ),
    )
    nxt = [m for m in legal_moves(st) if "play" in m and m["seat"] == next_seat]
    played = {str(m["play"]) for m in nxt}
    # The next seat holds trump (5 of trump), so it MUST play trump only.
    assert played == {"5" + trump}, f"arrastre did not force trump: {played}"


def test_arrastre_lets_a_void_seat_play_anything():
    """A seat void of trump is not forced to play a non-existent trump — the
    gate lifts and they may play any card (their best card)."""
    from parlorlab.state import replace as _rep

    st = _to_play(new_game(_doc(), seed=6))
    leader = (st.dealer + 1) % 4
    trump = st.mech["lastDealt"][-1]
    next_seat = (leader + 1) % 4
    # Three cards, none of trump.
    offs = [s for s in ("C", "D", "H", "S") if s != trump][:3]
    # Next seat holds NO trump.
    zones = st.zones.put(
        "hand",
        next_seat,
        type(st.zones.get("hand", next_seat))(
            ("2" + offs[0], "3" + offs[1], "4" + offs[2]), (True, True, True)
        ),
    )
    zones = zones.put(
        "hand",
        leader,
        type(zones.get("hand", leader))(
            ("A" + trump, "2" + offs[0], "3" + offs[1]), (True, True, True)
        ),
    )
    st = _rep(st, zones=zones)
    st = apply(st, next(m for m in legal_moves(st) if m.get("call") == "force"))
    st = apply(
        st,
        next(
            m
            for m in legal_moves(st)
            if "play" in m and m["seat"] == leader and str(m["play"]) == "A" + trump
        ),
    )
    nxt = [m for m in legal_moves(st) if "play" in m and m["seat"] == next_seat]
    assert len(nxt) == 3, "a void seat may play any of its cards"
