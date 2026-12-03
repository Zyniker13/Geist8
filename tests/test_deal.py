"""Tests for the deal mechanic."""

import random
from pathlib import Path

from parlorlab.deal import apply_deal, first_dealer
from parlorlab.load import load_ruleset, new_state

ROOT = Path(__file__).resolve().parent.parent
INPUTS = ROOT / "inputs"


def dealt(doc_path: Path, players: int | None = None, seed: int = 7):
    doc = load_ruleset(doc_path)
    state = new_state(doc, num_players=players)
    rng = random.Random(seed)
    return doc, apply_deal(state, rng)


def test_hearts_deal() -> None:
    _, s = dealt(INPUTS / "examples" / "hearts.standard.ruleset.json")
    assert s.zones.get("hand", 0).cards, "hand empty"
    total = sum(len(s.zones.get("hand", i).cards) for i in range(4))
    assert total == 52
    # every card is face up in hands
    assert all(s.zones.get("hand", i).faces for i in range(4))


def test_euchre_deal_with_kitty() -> None:
    _, s = dealt(INPUTS / "examples" / "euchre.standard.ruleset.json")
    total = sum(len(s.zones.get("hand", i).cards) for i in range(4))
    assert total == 20
    up = s.zones.get("upcard")
    assert len(up.cards) == 1 and up.faces == (True,)
    kitty = s.zones.get("kitty")
    assert len(kitty.cards) == 3
    deck_total = total + len(up.cards) + len(kitty.cards) + len(s.zones.get("stock").cards)
    assert deck_total == 24


def test_war_deal_26_each() -> None:
    _, s = dealt(INPUTS / "rulesets" / "war.standard.ruleset.json")
    assert len(s.zones.get("hand", 0).cards) == 26
    assert len(s.zones.get("hand", 1).cards) == 26
    assert len(s.zones.get("stock").cards) == 0


def test_klondike_columns() -> None:
    _, s = dealt(INPUTS / "rulesets" / "klondike.standard.ruleset.json")
    assert sum(len(s.zones.get("tableau", i).cards) for i in range(7)) == 28
    # top card of each column face up; others face down
    for i in range(7):
        z = s.zones.get("tableau", i)
        assert z.faces[-1] is True
        assert all(not f for f in z.faces[:-1])
    assert len(s.zones.get("stock").cards) == 24


def test_spider_distribution() -> None:
    _, s = dealt(INPUTS / "rulesets" / "spider.standard.ruleset.json")
    counts = [len(s.zones.get("tableau", i).cards) for i in range(10)]
    assert counts == [6, 6, 6, 6, 5, 5, 5, 5, 5, 5]
    assert len(s.zones.get("stock").cards) == 50


def test_deal_is_seeded() -> None:
    doc, s1 = dealt(INPUTS / "examples" / "hearts.standard.ruleset.json", seed=11)
    _, s2 = dealt(INPUTS / "examples" / "hearts.standard.ruleset.json", seed=11)
    _, s3 = dealt(INPUTS / "examples" / "hearts.standard.ruleset.json", seed=12)
    assert s1.zones.get("hand", 0).cards == s2.zones.get("hand", 0).cards
    assert s1.zones.get("hand", 0).cards != s3.zones.get("hand", 0).cards


def test_first_jack_dealer_spades() -> None:
    doc = load_ruleset(INPUTS / "rulesets" / "spades.standard.ruleset.json")
    state = new_state(doc)
    rng = random.Random(3)
    state = apply_deal(state, rng)
    _, dealer = first_dealer(doc, state, rng)
    assert 0 <= dealer < 4


def test_cribbage_crib_stock_leftover() -> None:
    _, s = dealt(INPUTS / "examples" / "cribbage.six-card.ruleset.json", players=2)
    total = sum(len(s.zones.get("hand", i).cards) for i in range(2))
    assert total == 12
    assert len(s.zones.get("stock").cards) == 52 - 12
