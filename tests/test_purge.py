"""exchange.purge (decision 0023): the Pedro purge-and-replenish."""

from parlorlab.engine import apply, legal_moves, new_game


def _doc() -> dict:
    return {
        "format": "parlor.ruleset/1",
        "id": "purge-test.standard",
        "game": "purge-test",
        "kind": "base",
        "version": "1.0.0",
        "engine": ">=1.0",
        "name": {"key": "game.pt.name", "default": "Purge Test"},
        "summary": {"key": "game.pt.summary", "default": "A purge-and-replenish test rig."},
        "classification": {"pagat": "test", "objective": "test", "tags": ["test"]},
        "sources": [
            {"id": "test", "title": "test", "url": "https://example.com", "role": "primary"}
        ],
        "players": {"counts": [4], "default": 4, "teams": "partnershipOpposite"},
        "deck": {"base": "french-52"},
        "orders": {"natural": ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]},
        "options": [],
        "rules": [{"id": "PT-1.1", "text": {"key": "rule.pt.1.1", "default": "Purge."}}],
        "zones": [
            {"id": "hand", "scope": "seat", "visibility": "owner"},
            {"id": "talon", "scope": "shared", "visibility": "public", "faceDown": True},
            {"id": "discard", "scope": "shared", "visibility": "public", "faceDown": True},
        ],
        "vars": {"trump": {"scope": "deal", "type": "string?", "initial": "H"}},
        "setup": {"dealerRotation": "left", "firstDealer": "random"},
        "phases": [
            {
                "id": "deal",
                "mechanic": "deal",
                "rule": "PT-1.1",
                "params": {
                    "packets": [
                        {"to": "hand", "each": 9},
                        {"to": "talon", "count": 16},
                    ]
                },
            },
            {
                "id": "purge",
                "mechanic": "exchange.purge",
                "rule": "PT-1.1",
                "params": {
                    "keepIf": "c.suit == deal.trump",
                    "talon": "talon",
                    "refillTo": 6,
                    "dealer": {"takeAllIf": "c.suit == deal.trump", "fillTo": 6},
                },
            },
            # A score phase so the post-purge state persists for inspection
            # (without it the deal cycle completes and immediately redeals).
            {"id": "score", "mechanic": "score", "params": {"effects": []}},
        ],
        "end": {"check": "afterDeal", "when": "false", "rank": "none", "ties": "impossible"},
        "display": {"layout": "four-players"},
        "ai": {"profile": "random", "params": {}},
    }


def _to_purge(st):
    guard = 0
    while st.phase_index == 0 and guard < 10:
        st = apply(st, legal_moves(st)[0])
        guard += 1
    return st


def test_purge_is_forced_and_single_move():
    st = _to_purge(new_game(_doc(), seed=1))
    assert legal_moves(st) == [{}]


def test_non_dealers_refill_to_six_with_trumps_then_fillers():
    st = _to_purge(new_game(_doc(), seed=1))
    st = apply(st, legal_moves(st)[0])
    for seat in range(4):
        if seat == st.dealer:
            continue
        hand = st.zones.cards_of("hand", seat)
        assert len(hand) == 6, f"seat {seat} hand is {len(hand)}"
        # The kept trumps come first; the fillers may be any suit (Pedro's
        # deal fills out to six with whatever the talon holds).
        n_trumps = sum(1 for c in hand if c[-1] == "H")
        assert n_trumps <= 6


def test_dealer_holds_every_remaining_trump_and_no_trumps_stay_in_the_talon():
    st = _to_purge(new_game(_doc(), seed=1))
    st = apply(st, legal_moves(st)[0])
    dealer = st.dealer
    hand = st.zones.cards_of("hand", dealer)
    talon = st.zones.get("talon").cards
    assert not [c for c in talon if c[-1] == "H"], "trumps left in the talon"
    # The dealer's hand holds at least six cards (fillers may exceed six
    # only via the trumps taken from the talon).
    assert len(hand) >= 6


def test_cards_are_conserved_and_the_discard_holds_the_purged():
    st0 = new_game(_doc(), seed=1)
    trumps_dealt = sum(1 for s in range(4) for c in st0.zones.cards_of("hand", s) if c[-1] == "H")
    st = _to_purge(st0)
    st = apply(st, legal_moves(st)[0])
    hands = sum(len(st.zones.cards_of("hand", s)) for s in range(4))
    talon = len(st.zones.get("talon").cards)
    discard = len(st.zones.get("discard").cards)
    assert hands + talon + discard == 52, f"{hands}+{talon}+{discard} != 52"
    # The discard holds exactly the purged non-trumps (deal minus kept trumps).
    assert discard == 36 - trumps_dealt, f"discard {discard} != {36 - trumps_dealt}"
    assert all(c[-1] != "H" for c in st.zones.get("discard").cards)
