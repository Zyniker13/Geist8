"""The move effect's where(c, expr) card selector (decision 0049: Brisca seven exchange)."""

import parlorlab.engine  # noqa: F401  (registers mechanics)
from parlorlab.context import build_ctx
from parlorlab.effects import _selected_cards
from parlorlab.state import GameState, Zone, Zones


def _state(cards):
    return GameState(
        ruleset_id="t",
        num_seats=2,
        num_teams=2,
        zones=Zones(
            ids=("hand",),
            scopes={"hand": "seat"},
            entries={("hand", 0): Zone(cards=tuple(cards), faces=(True,) * len(cards))},
        ),
        vars={},
        rng_state=(),
    )


def _select(cards, expr):
    st, ctx = build_ctx(_state(cards))
    move = {
        "from": "hand",
        "to": "discard",
        "cards": f"where(c, {expr})",
        "fromSeat": "0",
    }
    return _selected_cards(st, move, ctx)


def test_where_selects_a_specific_card_by_rank_and_suit():
    """The seven exchange needs to name the seven of a suit — a specific card
    the all/top/playedBy selectors cannot."""
    assert _select(["7C", "AH", "KD"], "c.rank == '7' && c.suit == 'C'") == ("7C",)


def test_where_selects_nothing_when_no_card_matches():
    assert _select(["7C", "AH", "KD"], "c.rank == 'Q'") == ()


def test_where_can_select_several_cards():
    """A predicate may match more than one card (e.g. every trump)."""
    assert _select(["7C", "7D", "AH", "KD"], "c.rank == '7'") == ("7C", "7D")


def test_where_uses_the_card_member_accessors():
    """The binder exposes c.rank / c.suit / c.id like the fold primitives do."""
    assert _select(["10H", "QH", "KH"], "c.rank == '10'") == ("10H",)
    assert _select(["10H", "QH", "KH"], "c.suit == 'H'") == ("10H", "QH", "KH")
