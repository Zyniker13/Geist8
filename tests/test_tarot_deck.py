"""Tarot extension (proposal 0015): trump ids and Fool."""

from parlorlab.state import deck_cards


def test_deck_cards_materialises_trumps_and_fool() -> None:
    cards = deck_cards({"base": "french-52", "trumps": 3, "fool": True})
    assert "Trump1" in cards and "Trump2" in cards and "Trump3" in cards
    assert "Fool" in cards
    assert len(cards) == 52 + 3 + 1


def test_deck_cards_no_trumps_unchanged() -> None:
    cards = deck_cards({"base": "french-52"})
    assert "Trump1" not in cards and "Fool" not in cards
    assert len(cards) == 52


def test_tarot_56_cavalier_token_is_n() -> None:
    """Decision 0042: the tarot Cavalier's rank token is N (for kNight)."""
    cards = deck_cards({"base": "tarot-56", "trumps": 21, "fool": True})
    # The four Cavaliers are NC, ND, NH, NS — and there is no V card.
    cavaliers = [c for c in cards if c in ("NC", "ND", "NH", "NS")]
    assert len(cavaliers) == 4
    assert not [c for c in cards if c.startswith("V")]
    # 56 ordinary + 21 trumps + the Fool = 78.
    assert len(cards) == 78


def test_tarock_54_deck_is_32_suit_plus_22_trumps() -> None:
    """Decision 0015/0042: the Austrian Tarock 54 deck, asymmetric by colour."""
    cards = deck_cards({"base": "tarock-54", "trumps": 22})
    suit = [c for c in cards if not c.startswith("Trump")]
    trump = [c for c in cards if c.startswith("Trump")]
    assert len(cards) == 54
    assert len(suit) == 32 and len(trump) == 22
    # Black suits rank K,Q,NB,J,10,9,8,7; red suits K,Q,NB,J,1,2,3,4.
    assert sorted(c for c in suit if c.endswith("C")) == [
        "10C",
        "7C",
        "8C",
        "9C",
        "JC",
        "KC",
        "NBC",
        "QC",
    ]
    assert sorted(c for c in suit if c.endswith("H")) == [
        "1H",
        "2H",
        "3H",
        "4H",
        "JH",
        "KH",
        "NBH",
        "QH",
    ]
    # Trump22 is the Skues, the highest trump.
    assert trump[-1] == "Trump22"
