"""exchange.proposal (proposal 0019): the Écarté "Je propose" loop."""

from parlorlab.engine import apply, is_finished, legal_moves, new_game


def _doc() -> dict:
    """A minimal two-seat proposal-exchange rig on the Piquet 32 pack."""
    return {
        "format": "parlor.ruleset/1",
        "id": "proposal-exchange-test.standard",
        "game": "proposal-exchange-test",
        "kind": "base",
        "version": "1.0.0",
        "engine": ">=1.0",
        "name": {"key": "game.pet.name", "default": "Proposal Exchange Test"},
        "summary": {"key": "game.pet.summary", "default": "A proposal-exchange test rig."},
        "classification": {
            "pagat": "test",
            "objective": "test",
            "tags": ["test"],
        },
        "sources": [
            {"id": "test", "title": "test", "url": "https://example.com", "role": "primary"}
        ],
        "players": {"counts": [2], "default": 2, "teams": "none"},
        "deck": {
            "base": "french-52",
            "remove": [
                "2C",
                "2D",
                "2H",
                "2S",
                "3C",
                "3D",
                "3H",
                "3S",
                "4C",
                "4D",
                "4H",
                "4S",
                "5C",
                "5D",
                "5H",
                "5S",
                "6C",
                "6D",
                "6H",
                "6S",
            ],
        },
        "orders": {"natural": ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]},
        "options": [],
        "rules": [{"id": "PET-1.1", "text": {"key": "rule.pet.1.1", "default": "Propose."}}],
        "zones": [
            {"id": "hand", "scope": "seat", "visibility": "owner"},
            {"id": "talon", "scope": "shared", "visibility": "public", "faceDown": True},
            {"id": "discard", "scope": "shared", "visibility": "public", "faceDown": True},
            {"id": "trumpCard", "scope": "shared", "visibility": "public"},
        ],
        "vars": {
            "kingDeclared": {
                "scope": "seatDeal",
                "type": "bool",
                "initial": "false",
            },
        },
        "setup": {"dealerRotation": "left", "firstDealer": "random"},
        "phases": [
            {
                "id": "deal",
                "mechanic": "deal",
                "rule": "PET-1.1",
                "params": {
                    "packets": [
                        {"to": "hand", "each": 5, "faceDown": True},
                        {"to": "talon", "count": 21, "faceDown": True},
                    ],
                    "turnOver": {"from": "talon", "to": "trumpCard", "count": 1},
                },
            },
            {
                "id": "exchange",
                "mechanic": "exchange.proposal",
                "rule": "PET-1.1",
                "params": {
                    "proposer": "left(dealer, 1)",
                    "talon": "talon",
                    "discardTo": "discard",
                    "maxBuy": 5,
                    "declare": {
                        "id": "declareKing",
                        "allowed": (
                            "hand(seat).exists(c, c.rank == 'K' && c.suit == lastDealt().suit)"
                        ),
                        "set": "deal.kingDeclared[seat]",
                        "to": "true",
                    },
                },
            },
            {"id": "score", "mechanic": "score", "params": {"effects": []}},
        ],
        "end": {"check": "afterDeal", "when": "false", "rank": "none", "ties": "impossible"},
        "display": {"layout": "two-players"},
        "ai": {"profile": "random", "params": {}},
    }


def _to_exchange(st):
    guard = 0
    while st.phase_index == 0 and not is_finished(st) and guard < 10:
        st = apply(st, legal_moves(st)[0])
        guard += 1
    return st


def test_the_proposer_has_the_first_word():
    st = _to_exchange(new_game(_doc(), seed=1))
    proposer = (st.dealer + 1) % 2
    moves = legal_moves(st)
    calls = {m["call"] for m in moves if m["seat"] == proposer}
    assert "propose" in calls and "play" in calls
    # The responder has no word until a proposal is on the table.
    assert not [m for m in moves if m["call"] in ("buy", "reject")]


def test_buy_then_exchange_moves_cards_and_keeps_the_hand():
    st = _to_exchange(new_game(_doc(), seed=1))
    proposer = (st.dealer + 1) % 2
    responder = st.dealer
    moves = legal_moves(st)
    st = apply(st, next(m for m in moves if m["call"] == "propose"))
    moves = legal_moves(st)
    resp = [m for m in moves if m["seat"] == responder]
    assert {m["call"] for m in resp} == {"buy", "reject"}
    st = apply(st, next(m for m in moves if m["call"] == "buy"))
    moves = legal_moves(st)
    ex = [m for m in moves if m["call"] == "exchange"]
    assert ex and all(len(m["discard"]) >= 1 for m in ex)
    hand_before = len(st.zones.cards_of("hand", proposer))
    talon_before = len(st.zones.get("talon").cards)
    st = apply(st, next(m for m in ex if len(m["discard"]) == 2))
    assert len(st.zones.cards_of("hand", proposer)) == hand_before
    assert len(st.zones.get("talon").cards) == talon_before - 2
    assert len(st.zones.get("discard").cards) == 2
    assert st.mech.get("proposal_exchanges") == 1
    # The word returns to the proposer: propose again or play.
    moves = legal_moves(st)
    assert {m["call"] for m in moves if m["seat"] == proposer} >= {"propose", "play"}


def test_reject_and_play_end_the_exchange():
    for call in ("reject", "play"):
        st = _to_exchange(new_game(_doc(), seed=2))
        moves = legal_moves(st)
        st = apply(st, next(m for m in moves if m["call"] == "propose"))
        if call == "play":
            # The proposer may also simply play without proposing.
            st = _to_exchange(new_game(_doc(), seed=2))
            st = apply(st, next(m for m in legal_moves(st) if m["call"] == "play"))
        else:
            st = apply(st, next(m for m in legal_moves(st) if m["call"] == "reject"))
        assert any(e.get("event") == call for e in st.log)


def test_trump_king_declaration_is_single_shot_and_gated():
    st = _to_exchange(new_game(_doc(), seed=3))
    moves = legal_moves(st)
    decl = [m for m in moves if m["call"] == "declareKing"]
    trump_suit = st.mech["lastDealt"][-1]
    king = "K" + trump_suit
    holder = next(
        (s for s in (0, 1) if any(c == king for c in st.zones.cards_of("hand", s))),
        None,
    )
    if holder is None:
        # The king sits in the talon or the turned card: nobody may declare.
        assert not decl
        return
    assert decl and all(m["seat"] == holder for m in decl)
    st = apply(st, decl[0])
    assert st.vars["seat"]["kingDeclared"][holder] is True
    # Single-shot: the declaration is spent.
    assert not [m for m in legal_moves(st) if m["call"] == "declareKing"]
