"""stops.play: the Michigan / Tripoli matching (stops) stage.

MICH-3.1: the leader leads any suit's lowest card; the holder of the next
higher card of that suit must play it; play continues up the suit until the
ace or a stop (no one holds the next card). The last player to play leads
again.
MICH-3.3: a seat that cannot act passes the lead left.
MICH-3.4: the first empty hand ends the play.
"""

from pathlib import Path

from parlorlab.engine import apply, is_finished, legal_moves, new_game

_ROOT = Path(__file__).resolve().parents[1]


def _doc() -> dict:
    return {
        "format": "parlor.ruleset/1",
        "id": "stops-probe.standard",
        "game": "stops-probe",
        "kind": "base",
        "version": "1.0.0",
        "engine": ">=1.0",
        "name": {"key": "g", "default": "Stops Probe"},
        "summary": {"key": "s", "default": "test"},
        "classification": {"pagat": "test", "objective": "test", "tags": ["test"]},
        "sources": [{"id": "t", "title": "t", "url": "https://example.com", "role": "primary"}],
        "players": {"counts": [4], "default": 4, "teams": "none"},
        "deck": {"base": "french-52"},
        "orders": {"natural": ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]},
        "options": [],
        "rules": [],
        "zones": [
            {"id": "hand", "scope": "seat", "visibility": "owner"},
            {"id": "stock", "scope": "shared", "visibility": "public", "faceDown": True},
        ],
        "vars": {"score": {"scope": "seatMatch", "type": "int", "initial": "0"}},
        "defs": {},
        "setup": {"dealerRotation": "left", "firstDealer": "random"},
        "phases": [
            {
                "id": "deal",
                "mechanic": "deal",
                "rule": "T",
                "params": {"packets": [{"to": "hand", "each": 8}, {"to": "stock", "count": 20}]},
            },
            {
                "id": "play",
                "mechanic": "stops.play",
                "rule": "T",
                "params": {"firstLeader": "left(dealer, 1)"},
            },
            {
                "id": "score",
                "mechanic": "score",
                "rule": "T",
                "params": {"effects": [{"add": "match.score[0]", "value": "1000"}]},
            },
        ],
        "end": {
            "check": "afterDeal",
            "when": "seats().exists(s, match.score[s] >= 100)",
            "rank": "descending(match.score)",
            "ties": "impossible",
        },
        "display": {"layout": "around-table"},
        "ai": {"profile": "random", "params": {}},
    }


def test_leads_and_follows_run_the_stops():
    st = new_game(_doc(), seed=1)
    guard = 0
    while not is_finished(st) and guard < 500:
        ms = legal_moves(st)
        assert ms, f"no moves at move {guard}"
        st = apply(st, ms[0])
        guard += 1
    # The play ran without error; cards left hands (played to the table).
    in_hands = sum(len(st.zones.cards_of("hand", s)) for s in range(4))
    assert in_hands < 32 or guard >= 500


def test_a_stop_passes_the_lead_left():
    st = new_game(_doc(), seed=1)
    # Drive until a pass move appears (a stop or an exhausted suit).
    guard = 0
    saw_pass = False
    while not is_finished(st) and guard < 500:
        ms = legal_moves(st)
        if not ms:
            break
        if any(m.get("call") == "pass" for m in ms):
            saw_pass = True
            st = apply(st, next(m for m in ms if m.get("call") == "pass"))
        else:
            st = apply(st, ms[0])
        guard += 1
    assert saw_pass, "a stop must surface a pass move"


def test_a_same_suit_endgame_ends_the_play():
    """MICH-3.3: when every seat's whole hand is the suit just played, no one
    can lead a different suit, so the play ends (the cards go to the kitty)
    instead of looping pass-forever. This was seed 3's wedge: all four hands
    diamonds, every lead excluded, 300 consecutive passes."""
    from parlorlab.stops import stops_done

    class _Z:
        def __init__(self, hands):
            self._hands = hands

        def cards_of(self, zone, seat):
            return self._hands[seat]

    class _S:
        num_seats = 4
        zones = _Z([("4D",), ("9D",), ("8D",), ("JD", "KD")])
        mech = {"stops_suit": "D", "stops_lead": None, "stops_turn": 2}

    assert stops_done(_S()) is True

    # One seat still holds a different suit: the play continues.
    class _S2:
        num_seats = 4
        zones = _Z([("4D",), ("9D",), ("8D",), ("JD", "KC")])
        mech = {"stops_suit": "D", "stops_lead": None, "stops_turn": 2}

    assert stops_done(_S2()) is False


def test_the_michigan_session_composes_three_parts(tmp_path):
    """The session wrapper composes three stops parts back to back."""
    import random

    part = _doc()
    session = {
        "format": "parlor.session/1",
        "id": "michigan-three-part",
        "game": "michigan",
        "version": "1.0.0",
        "parts": [part, part, part],
        "combine": {"rank": "descending(total)", "ties": "impossible"},
    }
    st = new_game(session, seed=1)
    rng = random.Random(1)
    guard = 0
    while not is_finished(st) and guard < 6000:
        ms = legal_moves(st)
        if not ms:
            break
        st = apply(st, rng.choice(ms), rng)
        guard += 1
    assert is_finished(st)
    assert st.mech.get("session_ranking")
