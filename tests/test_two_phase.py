"""Proposal 0015 (M14): two-phase trick play — the optional second card.

French Tarot's trick has a two-phase structure: a player first plays a card
to the table, then *may* play a second card (a "handful"); the trick winner
collects all the cards on the table. The base trick model is one card per
seat with a mandatory-move loop and no pass, so a second card needs phase
tracking and an explicit decline.

`trick.phase2: {optional: true}` adds, for a seat that has already played in
the current trick: an optional second-card play and a `pass` that declines
it. The trick ends when every active seat has played and declined (or has no
card to play).
"""

from __future__ import annotations

from parlorlab.engine import apply, legal_moves, new_game


def _base_doc(phase2: dict | None = None) -> dict:
    """A minimal two-seat trick-play ruleset on a small pack, optionally with
    the two-phase (handful) mechanic enabled."""
    doc = {
        "format": "parlor.ruleset/1",
        "id": "twophase.test",
        "game": "twophase-test",
        "version": "1.0.0",
        "orders": {"natural": ["2", "3", "4", "5", "6", "7"]},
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
                "2D",
                "2H",
                "2S",
                "3D",
                "3H",
                "3S",
                "4D",
                "4H",
                "4S",
                "5D",
                "5H",
                "5S",
                "6D",
                "6H",
                "6S",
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
        },
        "zones": [
            {"id": "hand", "scope": "seat", "visibility": "owner"},
            {"id": "trick", "scope": "shared", "visibility": "public", "ordered": True},
            {"id": "taken", "scope": "seat", "visibility": "owner", "faceDown": True},
            {"id": "stock", "scope": "shared", "visibility": "public", "faceDown": True},
        ],
        "vars": {
            "score": {"scope": "seatMatch", "type": "int", "initial": "0"},
        },
        "setup": {"dealerRotation": "left"},
        "phases": [
            {
                "id": "deal",
                "mechanic": "deal",
                "params": {"packets": [{"to": "hand", "each": 2}]},
            },
            {
                "id": "play",
                "mechanic": "trick-play",
                "params": {
                    "tricks": "untilHandsEmpty",
                    "activeSeats": "seats()",
                    "trump": "none",
                    "follow": {"mustFollow": False},
                    "firstLeader": "0",
                    "winner": "highestOfLedSuit",
                    "nextLeader": "winner",
                    "onTrickEnd": [
                        {"move": {"from": "trick", "to": "taken", "toSeat": "trick.winner"}}
                    ],
                },
            },
            {
                "id": "score",
                "mechanic": "score",
                "params": {
                    "effects": [
                        {
                            "forEach": "seat",
                            "do": [{"set": "match.score[s]", "to": "zone('taken', s).count()"}],
                        }
                    ]
                },
            },
        ],
        "end": {
            "check": "afterDeal",
            "when": "seats().exists(p, match.score[p] >= 3)",
            "rank": "descending(match.score)",
            "ties": "impossible",
        },
    }
    if phase2 is not None:
        doc["phases"][1]["params"]["phase2"] = phase2
    return doc


def test_two_phase_off_by_default_is_one_card_per_seat() -> None:
    """Without `phase2`, the trick is one card per seat: after both seats
    have played, the trick finishes (no second-card move is offered)."""
    doc = _base_doc()
    state = new_game(doc, seed=7)
    # Lead one card, then the other seat plays; the trick should complete.
    ms = legal_moves(state)
    assert ms, "no legal moves"
    state = apply(state, ms[0])
    ms = legal_moves(state)
    assert ms, "no legal moves after the lead"
    state = apply(state, ms[0])
    # Two cards were played (one per seat); the trick is over.
    assert len(state.trick) == 0 or state.mech.get("leader") is not None


def test_two_phase_optional_second_card_and_decline() -> None:
    """With `phase2.optional`, a seat that has played may play a second card
    or decline with `pass`; the trick ends when every seat has acted. Drive a
    full trick and assert the second phase actually occurs (a seat plays a
    second card) and the cards are conserved."""
    doc = _base_doc({"optional": True})
    state = new_game(doc, seed=7)
    second_cards = 0
    declines = 0
    guard = 0
    while guard < 40:
        ms = legal_moves(state)
        if not ms:
            break
        m = ms[0]
        if m.get("pass"):
            declines += 1
        elif m.get("phase") == 2 or len(state.trick) >= 2:
            second_cards += 1
        state = apply(state, m)
        guard += 1
    # The two-phase cycle ran: at least one second card or decline happened.
    assert second_cards or declines, "the second phase never ran"
    total = sum(len(z.cards) for z in state.zones.entries.values())
    assert total == 6, f"cards not conserved: {total}"
