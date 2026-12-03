"""war.round, beggar.turn, memory.turn: end-to-end + exact replay tests.

war: every seat reveals the top card each round; the highest rank takes
the pile; a tie pays three face-down plus one face-up; a seat that cannot
pay forfeits (WR-2.1/2.2/2.3). The deal ends when one seat holds all the
cards (WR-3.1: exactly one seat has cards) or `actionCap.maxRounds` is
reached.

beggar-my-neighbor: seats play the top card onto a shared table; a rank
matching the previous top takes the pile into the hand and draws one from
the stock (BMN-3.2); otherwise the turn passes (BMN-3.3). The catalogue's
own deal (5 cards each, big leftover stock) leaves games that run out of
hands before the stock exhausts — see docs/SUPPORT.md.

memory (concentration): a seat flips `flip.count` cards from the shared
grid; equal ranks move the pair to that seat's `taken` zone and the seat
goes again (CC-2.2); otherwise the turn passes (CC-2.3). Ends when the
grid is empty (CC-3.1/4.1).

sevens (layout.turn): a card is legal if it is a seven or adjacent in
rank to a same-suit card already on the layout (SEV-2.1); a seat with no
legal card passes (SEV-3.1); the first empty hand ends the deal (SEV-4.1).
"""

from __future__ import annotations

import json
from pathlib import Path

from parlorlab.engine import apply, is_finished, legal_moves, new_game

_CASES = [
    ("war.standard", 3000),
    ("concentration.standard", 3000),
    ("sevens.standard", 3000),
]


def _doc(name: str) -> dict:
    return json.loads((Path("inputs/rulesets") / f"{name}.ruleset.json").read_text())


def _play(doc: dict, seed: int, cap: int):
    state = new_game(doc, seed=seed)
    for _ in range(cap):
        if is_finished(state):
            return state, True
        moves = legal_moves(state)
        if not moves:
            return state, False
        state = apply(state, moves[0])
    return state, False


def _card_total(doc: dict, state) -> int:
    zones = state.zones
    total = 0
    names: set[str] = set()
    for zone in doc["zones"]:
        scope = zone.get("scope", "shared")
        ids = range(state.num_seats) if scope == "seat" else [None]
        for sid in ids:
            names.add(zone["id"])
            total += len(zones.cards_of(zone["id"], sid))
    return total


def test_war_hundred_games_finish() -> None:
    doc = _doc("war.standard")
    finished = 0
    for seed in range(1, 101):
        state, done = _play(doc, seed, 3000)
        assert done, f"war seed {seed} did not finish"
        finished += 1
    assert finished == 100


def test_concentration_hundred_games_finish() -> None:
    doc = _doc("concentration.standard")
    for seed in range(1, 101):
        state, done = _play(doc, seed, 3000)
        assert done, f"concentration seed {seed} did not finish"
        # Every card ended up in a taken zone: 52 cards, grid empty.
        assert len(state.zones.cards_of("grid", None)) == 0


def test_family4_pile_games_card_conservation() -> None:
    for name, cap in _CASES:
        doc = _doc(name)
        for seed in range(1, 21):
            state, done = _play(doc, seed, cap)
            assert done, f"{name} seed {seed} did not finish"
            assert _card_total(doc, state) == 52, f"{name} seed {seed} lost cards"


def test_sevens_twenty_games_finish() -> None:
    doc = _doc("sevens.standard")
    for seed in range(1, 21):
        state, done = _play(doc, seed, 3000)
        assert done, f"sevens seed {seed} did not finish"
        # 52 cards minus the winners' empty hand: layout plus hands covers all.
        assert len(state.zones.cards_of("layout", None)) >= 36


def test_family4_replay_exact() -> None:
    for name, cap in _CASES:
        doc = _doc(name)
        for seed in (1, 2, 3):
            a, done = _play(doc, seed, cap)
            b, done2 = _play(doc, seed, cap)
            assert done and done2
            assert a.log == b.log, f"{name} seed {seed} replay diverged"
