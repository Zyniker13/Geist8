"""Tests for core state values."""

import pytest

from parlorlab.state import Zone, deck_cards


def test_deck_cards_french52() -> None:
    cards = deck_cards({"base": "french-52"})
    assert len(cards) == 52
    assert "2C" in cards and "AS" in cards and "10H" in cards


def test_deck_cards_pinochle_double() -> None:
    # euchre-24 minus the four 9s, x4 copies = 80 cards.
    cards = deck_cards({"base": "euchre-24", "copies": 4, "remove": ["9C", "9D", "9H", "9S"]})
    assert len(cards) == 80
    assert "9C" not in cards and "AC" in cards and cards.count("AC") == 4


def test_zone_stack_semantics() -> None:
    z = Zone((), ()).extend(("2C", "3C")).add("4C")
    assert z.cards == ("2C", "3C", "4C")
    z2, taken = z.take_top(2)
    assert taken == ("3C", "4C")
    assert z2.cards == ("2C",)


def test_zone_remove_all() -> None:
    z = Zone(("2C", "3C", "4C"), (True, True, True))
    z2 = z.remove_all(("3C",))
    assert z2.cards == ("2C", "4C")
    with pytest.raises(ValueError):
        z.remove_all(("5C",))
