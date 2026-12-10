"""auction.numericBid (decision 0045): a bidder-chosen integer trick-count plus a suit."""

from parlorlab.engine import apply, is_finished, legal_moves, new_game


def _doc() -> dict:
    """A minimal four-seat numeric-bid auction ruleset (Bid Euchre's bid)."""
    return {
        "format": "parlor.ruleset/1",
        "id": "numeric-bid-test.standard",
        "game": "numeric-bid-test",
        "kind": "base",
        "version": "1.0.0",
        "engine": ">=1.0",
        "name": {"key": "game.nbt.name", "default": "Numeric Bid Test"},
        "summary": {"key": "game.nbt.summary", "default": "A numeric-bid auction test rig."},
        "classification": {
            "pagat": "test",
            "objective": "test",
            "tags": ["test"],
        },
        "sources": [
            {"id": "test", "title": "test", "url": "https://example.com", "role": "primary"}
        ],
        "players": {"counts": [4], "default": 4, "teams": "none"},
        "deck": {"base": "french-52"},
        "orders": {"natural": ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]},
        "options": [],
        "rules": [{"id": "NBT-1.1", "text": {"key": "rule.nbt.1.1", "default": "Bid."}}],
        "zones": [
            {"id": "hand", "scope": "seat", "visibility": "owner"},
            {"id": "trick", "scope": "shared", "visibility": "public", "ordered": True},
            {"id": "taken", "scope": "seat", "visibility": "owner", "faceDown": True},
            {"id": "stock", "scope": "shared", "visibility": "public", "faceDown": True},
        ],
        "vars": {
            "declarer": {"scope": "deal", "type": "seat?", "initial": "null"},
            "bid": {"scope": "seatDeal", "type": "int", "initial": "0"},
            "bidSuit": {"scope": "seatDeal", "type": "string?", "initial": "null"},
            "passed": {"scope": "seatDeal", "type": "bool", "initial": "false"},
        },
        "setup": {"dealerRotation": "left", "firstDealer": "random"},
        "phases": [
            {
                "id": "deal",
                "mechanic": "deal",
                "rule": "NBT-1.1",
                "params": {"packets": [{"to": "hand", "each": 5}, {"to": "stock", "count": 32}]},
            },
            {
                "id": "contract",
                "mechanic": "auction.rounds",
                "rule": "NBT-1.1",
                "params": {
                    "firstBidder": "left(dealer, 1)",
                    "rounds": [
                        {
                            "id": "bid",
                            "calls": [
                                {
                                    "id": "pass",
                                    "allowed": "deal.passed[seat] == false",
                                    "sets": [{"set": "deal.passed[seat]", "to": "true"}],
                                },
                                {
                                    "id": "bid",
                                    "kind": "numericBid",
                                    "min": 1,
                                    "max": 5,
                                    "suits": ["H", "D", "C", "S", "NT"],
                                    "sets": [
                                        {"set": "deal.bid[seat]", "to": "call.count"},
                                        {"set": "deal.bidSuit[seat]", "to": "call.suit"},
                                        {"set": "deal.declarer", "to": "seat"},
                                    ],
                                },
                            ],
                        }
                    ],
                    "allPass": {"action": "redeal"},
                },
            },
        ],
        "end": {"check": "afterDeal", "when": "false", "rank": "none", "ties": "impossible"},
        "display": {"layout": "four-players"},
        "ai": {"profile": "random", "params": {}},
    }


def test_numeric_bid_offers_count_above_current():
    """A numericBid offers every (count, suit) with count strictly above the
    highest count bid so far."""
    from parlorlab.auction import _numeric_bid_values

    call = {"kind": "numericBid", "min": 1, "max": 5, "suits": ["H", "S"]}
    # No bid yet: counts 1..5.
    pairs = _numeric_bid_values(call, 0)
    assert {p["count"] for p in pairs} == {1, 2, 3, 4, 5}
    # After a 3-bid: only counts 4 and 5.
    pairs = _numeric_bid_values(call, 3)
    assert {p["count"] for p in pairs} == {4, 5}


def test_current_bid_count_reads_the_deal_table():
    from parlorlab.auction import _current_bid_count

    class _S:
        vars = {"deal": {"bid": {0: 2, 1: 4, 2: 1}}}
        var_scope = {"bid": "deal"}

    assert _current_bid_count(_S()) == 4

    class _S2:
        vars = {"deal": {"bid": {}}}
        var_scope = {"bid": "deal"}

    assert _current_bid_count(_S2()) == 0

    # A seatDeal bid lives in the seat scope, not the deal scope.
    class _S3:
        vars = {"seat": {"bid": {0: 1, 1: 3}}, "deal": {}}
        var_scope = {"bid": "seat"}

    assert _current_bid_count(_S3()) == 3


def test_numeric_bid_moves_carry_count_and_suit():
    """The legal moves a numericBid call produces carry a {count, suit} param."""
    doc = _doc()
    st = new_game(doc, seed=1)
    # Drive to the contract phase (the deal phase runs automatically).
    guard = 0
    while st.phase_index == 0 and not is_finished(st) and guard < 20:
        ms = legal_moves(st)
        st = apply(st, ms[0])
        guard += 1
    # Now in the contract phase: collect the numericBid moves.
    bid_moves = [m for m in legal_moves(st) if m.get("call") == "bid"]
    assert bid_moves, "no numericBid moves offered"
    for m in bid_moves:
        assert isinstance(m["param"], dict)
        assert "count" in m["param"] and "suit" in m["param"]
        assert m["param"]["count"] >= 1


def test_numeric_bid_strict_increase_across_bids():
    """After a numeric bid, the next bidder's offers start one count higher."""
    doc = _doc()
    st = new_game(doc, seed=3)
    guard = 0
    while st.phase_index == 0 and not is_finished(st) and guard < 20:
        ms = legal_moves(st)
        st = apply(st, ms[0])
        guard += 1
    # First bidder bids the minimum (count 1).
    first = next(m for m in legal_moves(st) if m.get("call") == "bid")
    st = apply(st, first)
    # Rotate to the next seat's turn and collect its bids.
    guard = 0
    while not is_finished(st) and guard < 20:
        ms = legal_moves(st)
        bids = [m for m in ms if m.get("call") == "bid"]
        if bids:
            counts = {m["param"]["count"] for m in bids}
            # Every offered count must exceed the 1 already bid.
            assert min(counts) >= 2, f"expected strict increase, got {counts}"
            break
        st = apply(st, ms[0])
        guard += 1
