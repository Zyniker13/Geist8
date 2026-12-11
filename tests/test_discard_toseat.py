"""exchange.discardTo: the `toSeat` destination (Ninety-Nine 0025).

Ninety-Nine's bid-cards go to each seat's OWN face-down zone (the bid is
derived from that seat's bid-card suits), so the discard needs a
per-seat destination: `toSeat: "bidCards"` writes the discarded cards to
the acting seat's own `bidCards` zone instead of a shared one.
"""

from parlorlab.engine import apply, legal_moves, new_game


def _doc() -> dict:
    return {
        "format": "parlor.ruleset/1",
        "id": "discard-toseat-test.standard",
        "game": "discard-toseat-test",
        "kind": "base",
        "version": "1.0.0",
        "engine": ">=1.0",
        "name": {"key": "game.dtd.name", "default": "Discard ToSeat Test"},
        "summary": {"key": "game.dtd.summary", "default": "A toSeat discard test rig."},
        "classification": {"pagat": "test", "objective": "test", "tags": ["test"]},
        "sources": [
            {"id": "test", "title": "test", "url": "https://example.com", "role": "primary"}
        ],
        "players": {"counts": [3], "default": 3, "teams": "none"},
        "deck": {"base": "french-52"},
        "orders": {"natural": ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]},
        "options": [],
        "rules": [{"id": "DTD-1.1", "text": {"key": "rule.dtd.1.1", "default": "Discard."}}],
        "zones": [
            {"id": "hand", "scope": "seat", "visibility": "owner"},
            {
                "id": "bidCards",
                "scope": "seat",
                "visibility": "owner",
                "faceDown": True,
            },
            {"id": "stock", "scope": "shared", "visibility": "public", "faceDown": True},
        ],
        "vars": {},
        "setup": {"dealerRotation": "left", "firstDealer": "random"},
        "phases": [
            {
                "id": "deal",
                "mechanic": "deal",
                "rule": "DTD-1.1",
                "params": {"packets": [{"to": "hand", "each": 12}, {"to": "stock", "count": 0}]},
            },
            {
                "id": "discard",
                "mechanic": "exchange.discardTo",
                "rule": "DTD-1.1",
                "params": {"count": 3, "to": "bidCards", "toSeat": "bidCards"},
            },
            {"id": "score", "mechanic": "score", "params": {"effects": []}},
        ],
        "end": {"check": "afterDeal", "when": "false", "rank": "none", "ties": "impossible"},
        "display": {"layout": "three-players"},
        "ai": {"profile": "random", "params": {}},
    }


def _to_discard(st):
    # Drive every seat's discard: the phase stays current until all 3 seats
    # have discarded (discarded {0,1,2} all True), then advances to score.
    guard = 0
    while not st.mech.get("discarded", {}) or len(st.mech["discarded"]) < 3:
        ms = legal_moves(st)
        if not ms:
            break
        st = apply(st, ms[0])
        guard += 1
        if guard > 20:
            break
    return st


def test_toSeat_writes_each_discard_to_the_acting_seat_zone():
    st = _to_discard(new_game(_doc(), seed=1))
    # Every seat discarded 3 into its OWN bidCards zone.
    for seat in range(3):
        cards = st.zones.cards_of("bidCards", seat)
        assert len(cards) == 3, f"seat {seat} bidCards has {len(cards)}"
    # The shared bidCards zone is empty (nothing went to a shared zone).
    assert len(st.zones.cards_of("bidCards", None)) == 0


def test_hand_is_reduced_and_conservation_holds():
    st0 = new_game(_doc(), seed=2)
    st = _to_discard(st0)
    total = sum(len(st.zones.cards_of("hand", s)) for s in range(3))
    bids = sum(len(st.zones.cards_of("bidCards", s)) for s in range(3))
    assert total == 36 - 9, f"hands hold {total}, expected 27"
    assert total + bids == 36, f"{total}+{bids} != 36"
