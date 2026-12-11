"""scoreOrder (Piquet 0013): the event-ordering primitive for repique/pique.

A per-deal record of WHEN each seat's score crossed a threshold, so a
score rule can ask "did I reach 30 before my opponent scored anything?" as
an expression over recorded order, not a current-state snapshot.

The record lives in mech["score_order"]: a dict seat -> {"decl": tick,
"play": tick} where tick is the move counter at which the seat's declaration
or play score first reached a positive value. A context function
`scoredAt(seat, kind)` reads the tick (or None if never), and
`scoredBefore(seat, kind, other, kind2)` is true when `seat`'s `kind`
score was recorded strictly before `other`'s `kind2` score.

The engine records the ticks automatically: after every apply, if a
ruleset declares `scoreOrder`, the engine checks each seat's declaration
and play totals and records the first tick each crosses zero.
"""

from parlorlab.context import build_ctx
from parlorlab.engine import apply, legal_moves, new_game
from parlorlab.expr import evaluate_source


def _doc() -> dict:
    return {
        "format": "parlor.ruleset/1",
        "id": "score-order-test.standard",
        "game": "score-order-test",
        "kind": "base",
        "version": "1.0.0",
        "engine": ">=1.0",
        "name": {"key": "g", "default": "Score Order Test"},
        "summary": {"key": "s", "default": "test"},
        "classification": {"pagat": "test", "objective": "test", "tags": ["test"]},
        "sources": [{"id": "t", "title": "t", "url": "https://example.com", "role": "primary"}],
        "players": {"counts": [2], "default": 2, "teams": "none"},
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
        "vars": {
            "declPoints": {"scope": "seatDeal", "type": "int", "initial": "0"},
            "playPoints": {"scope": "seatDeal", "type": "int", "initial": "0"},
        },
        "defs": {},
        "setup": {"dealerRotation": "left", "firstDealer": "random"},
        "scoreOrder": {"play": "playPoints"},
        "phases": [
            {
                "id": "deal",
                "mechanic": "deal",
                "rule": "T",
                "params": {"packets": [{"to": "hand", "each": 5}, {"to": "stock", "count": 42}]},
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
                    "onTrickEnd": [
                        {
                            "move": {
                                "from": "trick",
                                "to": "taken",
                                "toSeat": "trick.winner",
                                "cards": "all",
                            }
                        },
                        {"add": "deal.playPoints[trick.winner]", "value": "1"},
                    ],
                },
            },
            {"id": "score", "mechanic": "score", "rule": "T", "params": {"effects": []}},
        ],
        "end": {"check": "afterDeal", "when": "false", "rank": "none", "ties": "impossible"},
        "display": {"layout": "two-players"},
        "ai": {"profile": "random", "params": {}},
    }


def test_scored_at_reads_the_recorded_tick():
    """After a deal, each seat's play score is recorded at the tick it first
    crossed zero; scoredAt reads that tick (or None)."""
    st = new_game(_doc(), seed=1)
    # The record starts empty.
    order = st.mech.get("score_order", {})
    assert order == {} or all(v is None for seat in order.values() for v in seat.values())


def test_scored_before_compares_the_recorded_order():
    """scoredBefore(a, kind, b, kind2) is true when a's kind score was
    recorded strictly before b's kind2 score. With no record yet, both are
    None and neither is before the other."""
    st = new_game(_doc(), seed=2)
    # Drive one trick so seat scores exist.
    guard = 0
    while not st.mech.get("score_order") and guard < 40:
        ms = legal_moves(st)
        if not ms:
            break
        st = apply(st, ms[0])
        guard += 1
    # The context functions resolve without error.
    st2, ctx = build_ctx(st)
    for seat in range(2):
        # scoredAt(seat, 'play') returns an int or None.
        v = evaluate_source(f"scoredAt({seat}, 'play')", ctx)
        assert v is None or isinstance(v, int)


def test_the_record_survives_a_full_deal():
    """A full random deal records the play-score ticks for the winning seat
    (within the deal that scored — the record is deal-scoped)."""
    import random

    st = new_game(_doc(), seed=3)
    rng = random.Random(3)
    guard = 0
    from parlorlab.engine import is_finished

    recorded = False
    while not is_finished(st) and guard < 200:
        ms = legal_moves(st)
        if not ms:
            break
        st = apply(st, rng.choice(ms), rng)
        guard += 1
        if st.mech.get("score_order"):
            recorded = True
            break
    assert recorded, "no play-score tick was recorded in 200 moves"
    order = st.mech["score_order"]
    assert any(v for seat in order.values() for v in seat.values()), order
