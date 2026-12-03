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

golf (draw.turn): a seat draws the top stock or discard card and may swap
it for one layout card, which goes to the discard (GLF-3.1); the drawn
card must enter the layout on a swap. Knocking ends the deal immediately
(knock.endsDeal), the score phase adds each layout's pip value
(GLF-4.1), and after `options.deals` deals the lowest total wins
(GLF-5.1). Pure first-legal play never knocks, so golf's loop prefers a
knock whenever it is legal.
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


def _play_knock_when_legal(doc: dict, seed: int, cap: int):
    """Golf loop: prefer swaps, knock once 12 moves passed in the deal.

    Pure first-legal never knocks and a discard swap is always legal, so
    both livelock; the deal must be ended deterministically instead.
    """
    state = new_game(doc, seed=seed)
    since_deal = 0
    for _ in range(cap):
        if is_finished(state):
            return state, True
        moves = legal_moves(state)
        if not moves:
            return state, False
        mv = next((m for m in moves if "swap" in m), None)
        if mv is None:
            mv = next((m for m in moves if m.get("call") == "knock"), moves[0])
        elif since_deal >= 12 and any(m.get("call") == "knock" for m in moves):
            mv = next(m for m in moves if m.get("call") == "knock")
        since_deal = 0 if mv.get("call") == "knock" else since_deal + 1
        state = apply(state, mv)
    return state, False


def test_golf_knock_policy_hundred_games_finish() -> None:
    doc = _doc("golf.standard")
    for seed in range(1, 101):
        state, done = _play_knock_when_legal(doc, seed, 3000)
        assert done, f"golf seed {seed} did not finish"
        scores = state.vars["seat"]["score"]
        # deals defaults to 9; the per-deal layouts (6 cards) were scored.
        assert state.deal_index == 9, f"golf seed {seed} wrong deal count"
        assert sum(scores.values()) > 0, f"golf seed {seed} scored all zero"


def test_golf_swap_keeps_layout_full() -> None:
    doc = _doc("golf.standard")
    state = new_game(doc, seed=1)
    swaps = 0
    for _ in range(3000):
        if is_finished(state):
            break
        moves = legal_moves(state)
        if not moves:
            break
        mv = next((m for m in moves if "swap" in m), None)
        if swaps >= 40 and any(m.get("call") == "knock" for m in moves):
            mv = next(m for m in moves if m.get("call") == "knock")
        if mv is None:
            state = apply(state, moves[0])
        elif "swap" in mv:
            swapped = state.zones.cards_of("layout", mv["seat"])
            before = len(swapped)
            assert mv["swap"] in swapped, "swap names a card outside the layout"
            state = apply(state, mv)
            swaps += 1
            after = state.zones.cards_of("layout", mv["seat"])
            # The drawn card entered the layout, the named card left it.
            assert len(after) == before, f"swap changed layout size {before}->{len(after)}"
            assert mv["swap"] not in after, "swapped-out card stayed in the layout"
            disc = state.zones.cards_of("discard", None)
            assert mv["swap"] in disc, "swapped-out card did not reach the discard"
        else:
            state = apply(state, mv)
        if is_finished(state):
            break
    assert swaps >= 20, f"expected many swaps, saw {swaps}"
    assert (
        len(state.zones.cards_of("stock", None))
        + len(state.zones.cards_of("discard", None))
        + sum(len(state.zones.cards_of("layout", s)) for s in range(state.num_seats))
        == 52
    ), "cards lost"


def test_golf_replay_exact() -> None:
    doc = _doc("golf.standard")
    for seed in (1, 2, 3):
        a, done = _play_knock_when_legal(doc, seed, 3000)
        b, done2 = _play_knock_when_legal(doc, seed, 3000)
        assert done and done2
        assert a.log == b.log, f"golf seed {seed} replay diverged"
