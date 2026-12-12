"""The seeded heuristic bidder (M22).

The naive-bidding exceptions (Pedro, Oh Hell, Contract Bridge) are recorded
because a uniformly random bidder overbids and the match never reaches its
target. This module is a SEEDED, DETERMINISTIC bidding policy: it counts the
seat's high cards and trumps and bids a level matched to that count, instead
of picking uniformly among the legal bids. It is a playtest OPTION — the
random player stays the default for every other check.

The policy is deliberately simple and rule-agnostic: it reads the legal bid
moves the auction offers (each with a `level` and optionally a `strain`),
estimates the acting seat's trick/point potential from its hand, and bids the
lowest level at or above that estimate, passing when no level is reachable.
Everything is seeded by the game's rng, so a replayed log reproduces the same
game.
"""

from __future__ import annotations

from typing import Any

from .state import GameState

_RANK = {
    "2": 2,
    "3": 3,
    "4": 4,
    "5": 5,
    "6": 6,
    "7": 7,
    "8": 8,
    "9": 9,
    "10": 10,
    "J": 11,
    "Q": 12,
    "K": 13,
    "A": 14,
}

# Oh Hell's bids are named tricks (zero..five); map a call name to its count.
_WORD_BIDS = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}


def _rank_of(card: str) -> int:
    return _RANK.get(card[:2] if card.startswith("10") else card[0], 0)


def _bid_count(move: dict[str, Any]) -> int | None:
    """The trick/point count a bid move commits to, or None when it is not a
    bid. A ladder/numeric bid carries `level`; Oh Hell's named-trick bids are
    the call name (zero..five)."""
    if move.get("call") == "bid":
        return int(move.get("level", 0))
    name = str(move.get("call", ""))
    if name in _WORD_BIDS:
        return _WORD_BIDS[name]
    return None


def _hand_potential(state: GameState, seat: int) -> int:
    """A crude trick/point estimate for the seat: high cards (J/Q/K/A) count
    as winners, plus a bonus for a long suit (a ruffing source). Seeded by
    nothing — it is a pure function of the hand, so the bid is deterministic
    given the deal."""
    hand = state.zones.cards_of("hand", seat)
    if not hand:
        return 0
    pts = sum(1 for c in hand if _rank_of(c) >= 11)
    from collections import Counter

    suits = Counter(c[-1] for c in hand)
    longest = max(suits.values()) if suits else 0
    # A long suit ruffs: each card beyond four is a potential trick.
    pts += max(0, longest - 4)
    return pts


def heuristic_bid(state: GameState, legal: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Pick a bid move with the heuristic policy, or None when the legal
    moves are not bids (the caller falls back to random play)."""
    bids = [m for m in legal if _bid_count(m) is not None]
    if not bids:
        return None
    seat = int(bids[0].get("seat", 0))
    target = _hand_potential(state, seat)
    reachable = [m for m in bids if int(_bid_count(m) or 0) >= target]
    if reachable:
        return min(
            reachable,
            key=lambda m: (int(_bid_count(m) or 0), str(m.get("strain", ""))),
        )
    passes = [m for m in legal if m.get("call") == "pass"]
    return passes[0] if passes else None
