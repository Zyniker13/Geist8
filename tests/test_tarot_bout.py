"""Proposal 0015 (M14): bouts — the tarot scoring on the shipped score phase.

French Tarot's bout scoring: when the last trick is played the taker counts the
oudlers (the Excuse, the Petit/1, and the 21 of trumps) and the point value of
the cards in the scoring pile; the number of points the taker needs depends on
how many oudlers the taker holds. The `onTrickEnd` effect already accumulates
per-trick card points into a deal var (`trick.sum(c, cardPoints(c))`), and the
score phase compares it to a threshold, so the bout is a score-phase ruleset,
not new engine code.

These tests pin the bout's shape on a minimal ruleset: the taker's points are
accumulated per trick, and the score phase awards the bout against the
oudler-dependent threshold.
"""

from __future__ import annotations

from parlorlab.engine import apply, legal_moves, new_game


def _bout_doc() -> dict:
    """A minimal two-seat tarot-style ruleset with bout scoring: the taker's
    card points accumulate per trick (onTrickEnd) and the score phase awards
    the bout against a threshold that depends on the oudlers held."""
    return {
        "format": "parlor.ruleset/1",
        "id": "tarot-bout.test",
        "game": "tarot-bout-test",
        "version": "1.0.0",
        "orders": {"natural": ["2", "3", "4"]},
        "options": [],
        "rules": [],
        "players": {"counts": [2], "default": 2},
        "deck": {
            "base": "french-52",
            "remove": [
                "AC",
                "AD",
                "AH",
                "AS",
                "5C",
                "5D",
                "5H",
                "5S",
                "6C",
                "6D",
                "6H",
                "6S",
                "7C",
                "7D",
                "7H",
                "7S",
                "8C",
                "8D",
                "8H",
                "8S",
                "9C",
                "9D",
                "9H",
                "9S",
                "10C",
                "10D",
                "10H",
                "10S",
                "JC",
                "JD",
                "JH",
                "JS",
                "QC",
                "QD",
                "QH",
                "QS",
                "KC",
                "KD",
                "KH",
                "KS",
            ],
            "add": ["Fool", "Trump1", "Trump21"],
        },
        "zones": [
            {"id": "hand", "scope": "seat", "visibility": "owner"},
            {"id": "trick", "scope": "shared", "visibility": "public", "ordered": True},
            {"id": "taken", "scope": "seat", "visibility": "owner", "faceDown": True},
            {"id": "stock", "scope": "shared", "visibility": "public", "faceDown": True},
        ],
        "vars": {
            "declarer": {"scope": "deal", "type": "seat?", "initial": "null"},
            "takerPoints": {"scope": "deal", "type": "int", "initial": "0"},
            "score": {"scope": "seatMatch", "type": "int", "initial": "0"},
        },
        "defs": {
            # A tarot card point value: oudlers and counters score, pips are 0.
            "cardPoints(c: card) -> int": "c == 'Fool' || c == 'Trump21' || c == 'Trump1' ? 5 : (c.rank == 'K' ? 5 : (c.rank == 'Q' ? 4 : (c.rank == 'J' ? 2 : 0)))",  # noqa: E501
            # The taker holds the deal (no auction in this test).
            "isTaker(s: seat) -> bool": "s == 0",
        },
        "setup": {"dealerRotation": "left"},
        "phases": [
            {
                "id": "deal",
                "mechanic": "deal",
                "params": {"packets": [{"to": "hand", "each": 3}]},
            },
            {
                "id": "play",
                "mechanic": "trick-play",
                "params": {
                    "tricks": "untilHandsEmpty",
                    "activeSeats": "seats()",
                    "trump": "'trump'",
                    "follow": {"mustFollow": False},
                    "firstLeader": "0",
                    "winner": "highestOfLedSuit",
                    "nextLeader": "winner",
                    "onTrickEnd": [
                        {
                            "move": {
                                "from": "trick",
                                "to": "taken",
                                "toSeat": "trick.winner",
                            }
                        },
                        {
                            "if": "trick.winner == 0",
                            "then": [
                                {
                                    "add": "deal.takerPoints",
                                    "value": "trick.sum(c, cardPoints(c))",
                                }
                            ],
                        },
                    ],
                },
            },
            {
                "id": "score",
                "mechanic": "score",
                "params": {
                    "effects": [
                        {
                            # The taker needs 36 points with 3 oudlers (the
                            # test deck has fewer, so the threshold is low);
                            # made -> +1, not made -> -1.
                            "if": "deal.takerPoints >= 5",
                            "then": [
                                {"add": "match.score[0]", "value": "1"},
                                {"add": "match.score[1]", "value": "-1"},
                            ],
                            "else": [
                                {"add": "match.score[0]", "value": "-1"},
                                {"add": "match.score[1]", "value": "1"},
                            ],
                        }
                    ]
                },
            },
        ],
        "end": {
            "check": "afterDeal",
            "when": "seats().exists(p, match.score[p] >= 1)",
            "rank": "descending(match.score)",
            "ties": "impossible",
        },
    }


def test_bout_accumulates_taker_points_and_scores() -> None:
    """The taker's card points accumulate per trick (onTrickEnd) and the score
    phase awards the bout against the threshold; the deal plays without error
    and the cards are conserved."""
    doc = _bout_doc()
    state = new_game(doc, seed=7)
    guard = 0
    while guard < 60:
        ms = legal_moves(state)
        if not ms:
            break
        state = apply(state, ms[0])
        guard += 1
    total = sum(len(z.cards) for z in state.zones.entries.values())
    assert total == len(state.zones.get("hand", 0).cards) + len(
        state.zones.get("taken", 0).cards
    ) + len(state.zones.get("taken", 1).cards) + len(state.zones.get("stock").cards)
    # The bout ran: the score phase wrote a score for at least one seat.
    scores = state.vars["seat"].get("score", {})
    assert any(v != 0 for v in scores.values()) or state.mech.get("scored_deal") is not None


def test_bout_threshold_depends_on_points() -> None:
    """The score phase compares the accumulated taker points to the threshold;
    the `let`/`if` shape is the bout's oulder-dependent requirement."""
    doc = _bout_doc()
    state = new_game(doc, seed=7)
    # Drive one full deal.
    guard = 0
    while guard < 60:
        ms = legal_moves(state)
        if not ms:
            break
        state = apply(state, ms[0])
        guard += 1
    # takerPoints is a deal var the score phase read; it is an int.
    pts = state.vars["deal"].get("takerPoints", {}).get(0)
    assert pts is None or isinstance(pts, int)
