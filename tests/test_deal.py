"""Tests for the deal mechanic."""

import random
from pathlib import Path

from parlorlab.deal import _deal_columns, apply_deal, first_dealer
from parlorlab.load import load_ruleset, new_state
from parlorlab.state import Zone, Zones

ROOT = Path(__file__).resolve().parent.parent
from parlorlab.paths import INPUTS  # noqa: E402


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


def test_deal_columns_empty_stock_stops() -> None:
    # A columned packet must stop when the stock runs dry, not spin forever
    # asking for cards the deck no longer has.
    zones = Zones(
        ids=("stock", "columns"),
        scopes={"stock": "shared", "columns": "shared"},
        entries={
            ("stock", None): Zone(("AH", "KD", "7S"), (False, False, False)),
            ("columns", 0): Zone((), ()),
            ("columns", 1): Zone((), ()),
        },
    )
    packet = {"to": "columns", "columns": 2, "distribution": "5-5", "topFaceUp": True}
    out = _deal_columns(zones, packet, "columns", "shared")
    sizes = [len(out.get("columns", i).cards) for i in range(2)]
    assert sizes == [2, 1]
    assert len(out.get("stock").cards) == 0


def test_freecell_deal_terminates() -> None:
    # freecell's distribution "7-7-7-7-7-7-6-6" asks for 54 cards of a
    # 52-card deck; the deal must drain the stock and stop (54 > 52).
    _, s = dealt(INPUTS / "rulesets" / "freecell.standard.ruleset.json")
    sizes = [len(s.zones.get("columns", i).cards) for i in range(8)]
    assert sizes == [7, 7, 7, 7, 6, 6, 6, 6]
    assert all(f for z in (s.zones.get("columns", i) for i in range(8)) for f in z.faces)
    assert len(s.zones.get("stock").cards) == 0


def test_spider_deal_two_copies() -> None:
    _, s = dealt(INPUTS / "rulesets" / "spider.standard.ruleset.json")
    sizes = [len(s.zones.get("tableau", i).cards) for i in range(10)]
    assert sizes == [6, 6, 6, 6, 5, 5, 5, 5, 5, 5]
    assert len(s.zones.get("stock").cards) == 50


def test_klondike_columns() -> None:
    _, s = dealt(INPUTS / "rulesets" / "klondike.standard.ruleset.json")
    assert sum(len(s.zones.get("tableau", i).cards) for i in range(7)) == 28
    # top card of each column face up; others face down
    for i in range(7):
        z = s.zones.get("tableau", i)
        assert z.faces[-1] is True
        assert all(not f for f in z.faces[:-1])
    assert len(s.zones.get("stock").cards) == 24


def test_yukon_face_up_count_deal() -> None:
    """Yukon (YK-1.1): columns of 1,6,7,8,9,10,11 with the top five cards of
    each column face up and the rest face down; no stock."""
    from parlorlab.deal import _deal_columns
    from parlorlab.state import Zone, Zones

    zones = Zones(ids=("tableau", "stock"), scopes={"tableau": "shared", "stock": "shared"})
    ranks = ("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")
    deck = Zone(tuple(f"{r}{s}" for s in "CDHS" for r in ranks), (False,) * 52)
    zones = zones.put("stock", None, deck)
    packet = {
        "to": "tableau",
        "columns": 7,
        "distribution": "1-6-7-8-9-10-11",
        "faceUpCount": 5,
    }
    zones = _deal_columns(zones, packet, "tableau", "shared")
    sizes = [len(zones.get("tableau", i).cards) for i in range(7)]
    assert sizes == [1, 6, 7, 8, 9, 10, 11], f"got {sizes}"
    for i in range(7):
        z = zones.get("tableau", i)
        face_up = sum(1 for f in z.faces if f)
        assert face_up == min(5, len(z.cards)), f"col {i}: {face_up} face up"
        # The face-up cards are the top of the column.
        assert all(z.faces[len(z.cards) - min(5, len(z.cards)) :])
    assert len(zones.get("stock").cards) == 0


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
