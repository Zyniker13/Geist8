"""trick-play dummy.seats (Preferans 0024): one controller plays several hands.

Play-in-the-light: a single whister plays from BOTH defenders' hands
(displayed face-up), as in contract bridge's dummy — but the existing
`dummy` spec controls exactly ONE seat. The extension is a `seats` list on
the dummy spec: when the dummy spec names several seats controlled by one
controller, each controlled seat's turn is played by the controller from
that seat's hand (the same move shape as the single-seat dummy: the move
carries the controller as 'seat' plus 'dummy' = the exposed seat).

The turn cycle is unchanged — it still rotates through the active seats —
so a controlled seat's turn simply routes to its controller.
"""

from parlorlab.engine import apply, legal_moves, new_game


def _doc() -> dict:
    return {
        "format": "parlor.ruleset/1",
        "id": "dummy-seats-test.standard",
        "game": "dummy-seats-test",
        "kind": "base",
        "version": "1.0.0",
        "engine": ">=1.0",
        "name": {"key": "g", "default": "Dummy Seats Test"},
        "summary": {"key": "s", "default": "test"},
        "classification": {"pagat": "test", "objective": "test", "tags": ["test"]},
        "sources": [{"id": "t", "title": "t", "url": "https://example.com", "role": "primary"}],
        "players": {"counts": [3], "default": 3, "teams": "none"},
        "deck": {"base": "french-52"},
        "orders": {"natural": ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]},
        "options": [],
        "rules": [],
        "zones": [
            {"id": "hand", "scope": "seat", "visibility": "owner"},
            {"id": "stock", "scope": "shared", "visibility": "public", "faceDown": True},
            {"id": "trick", "scope": "shared", "visibility": "public", "ordered": True},
            {"id": "taken", "scope": "seat", "visibility": "owner", "faceDown": True},
        ],
        "vars": {"declarer": {"scope": "deal", "type": "seat?", "initial": "null"}},
        "defs": {},
        "setup": {"dealerRotation": "left", "firstDealer": "random"},
        "phases": [
            {
                "id": "deal",
                "mechanic": "deal",
                "rule": "T",
                "params": {"packets": [{"to": "hand", "each": 3}, {"to": "stock", "count": 43}]},
            },
            {
                "id": "play",
                "mechanic": "trick-play",
                "rule": "T",
                "params": {
                    "tricks": "untilHandsEmpty",
                    "activeSeats": "seats()",
                    "trump": "none",
                    "follow": {"mustFollow": True},
                    "firstLeader": "left(dealer, 1)",
                    "winner": "highestOfLedSuit",
                    "nextLeader": "winner",
                    "dummy": {
                        "seats": ["1", "2"],
                        "controlledBy": "0",
                        "revealAfter": "openingLead",
                    },
                    "onTrickEnd": [
                        {
                            "move": {
                                "from": "trick",
                                "to": "taken",
                                "toSeat": "trick.winner",
                                "cards": "all",
                            }
                        }
                    ],
                },
            },
            {"id": "score", "mechanic": "score", "rule": "T", "params": {"effects": []}},
        ],
        "end": {"check": "afterDeal", "when": "false", "rank": "none", "ties": "impossible"},
        "display": {"layout": "three-players"},
        "ai": {"profile": "random", "params": {}},
    }


def _to_play(st):
    guard = 0
    while st.phase_index == 0 and guard < 10:
        st = apply(st, legal_moves(st)[0])
        guard += 1
    return st


def test_a_controlled_seat_turn_is_played_by_its_controller():
    """When the turn reaches a controlled seat (after the opening lead), the
    move is offered to the controller with 'dummy' = the controlled seat."""
    st = _to_play(new_game(_doc(), seed=1))
    # Lead one card (seat 1 leads first: left of dealer). The dummy opens
    # after the opening lead, so seat 2's turn routes to controller 0.
    moves = legal_moves(st)
    lead = next(m for m in moves if "play" in m)
    st = apply(st, lead)
    moves = legal_moves(st)
    # Seat 2 is controlled by 0; its turn is played by 0 from seat 2's hand.
    routed = [m for m in moves if m.get("dummy") == 2 and m["seat"] == 0]
    assert routed, f"seat 2's turn should route to controller 0: {moves}"


def test_the_controller_plays_from_the_controlled_seat_hand():
    """The routed move's card comes from the controlled seat's hand, and
    applying it removes the card from THAT hand (not the controller's)."""
    st = _to_play(new_game(_doc(), seed=2))
    lead = next(m for m in legal_moves(st) if "play" in m)
    st = apply(st, lead)
    moves = [m for m in legal_moves(st) if m.get("dummy") == 2 and m["seat"] == 0]
    assert moves
    m = moves[0]
    card = str(m["play"])
    before = len(st.zones.cards_of("hand", 2))
    st2 = apply(st, m)
    after = len(st2.zones.cards_of("hand", 2))
    assert after == before - 1, (
        f"the card left the controlled seat's hand: move {m} card {card} "
        f"before {before} after {after} hand2 {[str(c) for c in st.zones.cards_of('hand', 2)]}"
    )
    # The controller's own hand is untouched.
    assert len(st2.zones.cards_of("hand", 0)) == len(st.zones.cards_of("hand", 0))


def test_a_single_seat_dummy_still_works():
    """The existing one-seat dummy spec is unchanged by the seats extension."""
    doc = _doc()
    doc["phases"][1]["params"]["dummy"] = {
        "seat": "2",
        "controlledBy": "0",
        "revealAfter": "openingLead",
    }
    st = _to_play(new_game(doc, seed=3))
    lead = next(m for m in legal_moves(st) if "play" in m)
    st = apply(st, lead)
    moves = legal_moves(st)
    routed = [m for m in moves if m.get("dummy") == 2 and m["seat"] == 0]
    assert routed, "the single-seat dummy still routes seat 2 to controller 0"
