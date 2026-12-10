"""Trick-level set predicates (decision 0047): trick.hasRun / trick.hasFour."""

from dataclasses import replace

import parlorlab.engine  # noqa: F401  (registers mechanics)
from parlorlab.context import build_ctx
from parlorlab.expr import evaluate_source
from parlorlab.state import GameState, Zones

# The roem order, low to high: 7, 8, 9, 10, J, Q, K, A.
_ROEM = {"orders": {"roem": ["7", "8", "9", "10", "J", "Q", "K", "A"]}}


def _state(trick, ruleset=None):
    st = GameState(
        ruleset_id="t",
        num_seats=4,
        num_teams=2,
        zones=Zones(ids=(), scopes={}),
        vars={},
        trick=tuple(trick),
        rng_state=(),
    )
    return replace(st, ruleset=ruleset or _ROEM, var_scope={})


def _ctx(st):
    st2, ctx = build_ctx(st)
    return ctx


def test_has_run_of_four_in_roem_order():
    """A, K, Q, J of hearts is a run of four under the roem order."""
    ctx = _ctx(_state([(0, "AH"), (1, "KH"), (2, "QH"), (3, "JH")]))
    assert evaluate_source("trick.hasRun('roem', 'H', 4)", ctx) is True
    assert evaluate_source("trick.hasRun('roem', 'H', 3)", ctx) is True


def test_has_run_needs_enough_cards():
    """Four hearts cannot hold a run of five."""
    ctx = _ctx(_state([(0, "AH"), (1, "KH"), (2, "QH"), (3, "JH")]))
    assert evaluate_source("trick.hasRun('roem', 'H', 5)", ctx) is False


def test_has_run_rejects_a_non_run():
    """A, K, 9, 8 of hearts has no run of three (K and 9 are not adjacent)."""
    ctx = _ctx(_state([(0, "AH"), (1, "KH"), (2, "9H"), (3, "8H")]))
    assert evaluate_source("trick.hasRun('roem', 'H', 3)", ctx) is False
    assert evaluate_source("trick.hasRun('roem', 'H', 2)", ctx) is True  # 9, 8


def test_has_run_is_suit_specific():
    """The run must be in the named suit; a heart run is unaffected by a spade."""
    ctx = _ctx(_state([(0, "AH"), (1, "KH"), (2, "QH"), (3, "JS")]))
    # A, K, Q of hearts is still a run of three (the JS is a different suit).
    assert evaluate_source("trick.hasRun('roem', 'H', 3)", ctx) is True
    # But there is no run of three in spades (only the JS).
    assert evaluate_source("trick.hasRun('roem', 'S', 3)", ctx) is False
    # And a heart run of four is not present (only three hearts).
    assert evaluate_source("trick.hasRun('roem', 'H', 4)", ctx) is False


def test_has_four_of_a_suit():
    ctx = _ctx(_state([(0, "AH"), (1, "KH"), (2, "QH"), (3, "JH")]))
    assert evaluate_source("trick.hasFour('H')", ctx) is True
    assert evaluate_source("trick.hasFour('S')", ctx) is False


def test_fold_still_works_alongside_the_predicates():
    """Adding call_method to the trick view must not break trick.sum folds."""
    ctx = _ctx(_state([(0, "AH"), (1, "KH"), (2, "QH"), (3, "JH")]))
    assert evaluate_source("trick.sum(c, 1)", ctx) == 4
    assert evaluate_source("trick.count(c, c.suit == 'H')", ctx) == 4
