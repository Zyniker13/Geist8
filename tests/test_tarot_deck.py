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
