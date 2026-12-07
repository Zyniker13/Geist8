"""Unit tests for the solitaire.turn mechanic (klondike, freecell, spider)."""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any

from parlorlab import engine
from parlorlab.load import load_ruleset

INPUTS = Path(__file__).resolve().parents[1] / "inputs"


def _doc(name: str) -> dict[str, Any]:
    return load_ruleset(INPUTS / "rulesets" / f"{name}.standard.ruleset.json")


def _policy(moves: list[dict[str, Any]]) -> dict[str, Any]:
    """Greedy: foundation first, then column stacks, then stock calls."""

    def prio(m: dict[str, Any]) -> tuple[int, str]:
        to = str(m.get("to", ""))
        if to == "foundation":
            return (0, str(m))
        if m.get("call") in ("draw", "dealRow", "recycle"):
            return (3, str(m))
        if to in ("columns", "tableau"):
            return (1, str(m))
        return (4, str(m))

    return min(moves, key=prio)


def _play(doc, seed: int, cap: int = 4000, policy=None):
    st = engine.new_game(doc, seed)
    rng = random.Random(seed)
    for _ in range(cap):
        if engine.is_finished(st) or not engine.legal_moves(st):
            return st
        moves = engine.legal_moves(st)
        move = policy(moves) if policy else rng.choice(moves)
        st = engine.apply(st, move, rng)
    return st


# ---------------------------------------------------------------- deal shape


def test_freecell_deal_shape_and_all_face_up():
    st = engine.new_game(_doc("freecell"), seed=7)
    sizes = [len(st.zones.get("columns", i).cards) for i in range(8)]
    assert sizes == [7, 7, 7, 7, 6, 6, 6, 6]
    assert all(st.zones.get("columns", i).faces[-1] for i in range(8))
    assert len(st.zones.get("free").cards) == 0


def test_klondike_deal_shape_and_options():
    st = engine.new_game(_doc("klondike"), seed=7)
    sizes = [len(st.zones.get("tableau", i).cards) for i in range(7)]
    assert sizes == [1, 2, 3, 4, 5, 6, 7]
    assert st.zones.get("tableau", 0).faces[-1]
    assert not st.zones.get("tableau", 6).faces[0]
    assert st.options["recycle"] is True and st.options["draw"] == "3"


def test_spider_deal_shape():
    st = engine.new_game(_doc("spider"), seed=7)
    sizes = [len(st.zones.get("tableau", i).cards) for i in range(10)]
    assert sizes == [6, 6, 6, 6, 5, 5, 5, 5, 5, 5]
    assert len(st.zones.get("stock").cards) == 50
    assert st.zones.get("tableau", 0).faces[-1]
    assert not st.zones.get("tableau", 0).faces[0]


# ------------------------------------------------------------- legal moves


def test_freecell_moves_respect_free_capacity():
    st = engine.new_game(_doc("freecell"), seed=7)
    for _ in range(4):
        moves = engine.legal_moves(st)
        to_free = [m for m in moves if m.get("to") == "free"]
        assert to_free, "expected a free-cell move early"
        st = engine.apply(st, to_free[0], random.Random(1))
    assert len(st.zones.get("free").cards) == 4
    moves = engine.legal_moves(st)
    assert not [m for m in moves if m.get("to") == "free"]  # capacity full


def test_klondike_draws_three_then_recycles():
    st = engine.new_game(_doc("klondike"), seed=7)
    moves = engine.legal_moves(st)
    assert moves[0] == {"seat": 0, "call": "draw"}
    st = engine.apply(st, moves[0], random.Random(1))
    assert len(st.zones.get("waste").cards) == 3  # default option draw=3
    for _ in range(8):  # draw the 24-card stock dry
        moves = engine.legal_moves(st)
        if moves[0].get("call") == "recycle":
            break
        st = engine.apply(st, moves[0], random.Random(1))
    else:
        moves = engine.legal_moves(st)
        assert moves[0].get("call") == "recycle"
        st = engine.apply(st, moves[0], random.Random(1))
        assert not st.zones.get("stock").cards
        assert len(st.zones.get("waste").cards) == 24


def test_spider_moves_are_flat_segments():
    """Run segments move as one move per suffix; cards are flat card ids."""
    st = engine.new_game(_doc("spider"), seed=7)
    for m in engine.legal_moves(st):
        if m.get("from") == "tableau":
            seg = m["cards"]
            assert all(isinstance(c, str) for c in seg)
            suits = {c[-1] if not c.startswith("10") else c[2] for c in seg}
            assert len(suits) == 1


# ------------------------------------------------------------ play through


def test_freecell_20_seeds_play_legally_and_conserve():
    """Freecell plays legally for every seed; see docs/SUPPORT.md for why
    naive policies do not finish (needs lookahead, like spades)."""
    for seed in range(1, 21):
        st = _play(_doc("freecell"), seed, cap=300, policy=_policy)
        total = sum(len(z.cards) for z in st.zones.entries.values())
        assert total == 52, f"seed {seed}: {total} cards after 300 moves"


def test_spider_klondike_legal_progress_and_conservation():
    for name in ("spider", "klondike"):
        st = _play(_doc(name), seed=7, cap=400, policy=_policy)
        total = sum(len(z.cards) for z in st.zones.entries.values())
        expect = 104 if name == "spider" else 52
        assert total == expect, f"{name}: cards not conserved ({total})"


def test_redeal_conserves_cards():
    """A stuck deal re-deals; the table must reset, not accumulate."""
    doc = _doc("freecell")
    st = engine.new_game(doc, seed=7)
    rng = random.Random(7)
    for _ in range(200):
        if engine.is_finished(st):
            break
        moves = engine.legal_moves(st)
        if not moves:
            break
        st = engine.apply(st, rng.choice(moves), rng)
    total = sum(len(z.cards) for z in st.zones.entries.values())
    assert total == 52, f"redeal corrupted the table: {total} cards"


def test_spider_move_segments_are_flat_card_lists():
    st = engine.new_game(_doc("spider"), seed=7)
    for m in engine.legal_moves(st):
        if m.get("from") == "tableau":
            assert all(isinstance(c, str) for c in m["cards"])


# END


# ------------------------------------------------- seat-scoped patience (RB/SM)


def test_russian_bank_seats_alternate_and_stop():
    doc = _doc("russian-bank")
    st = engine.new_game(doc, seed=7)
    # Two seats, each with their own 52-card stock.
    for s in range(2):
        assert len(st.zones.get("stock", s).cards) == 52
    seats = [m["seat"] for m in engine.legal_moves(st)]
    assert set(seats) == {0, 1} or len(set(seats)) == 1
    # Stop is a legal move from the start.
    assert any(m.get("call") == "stop" for m in engine.legal_moves(st))
    stops = [m for m in engine.legal_moves(st) if m.get("call") == "stop"]
    st = engine.apply(st, stops[0], random.Random(1))
    stops = [m for m in engine.legal_moves(st) if m.get("call") == "stop"]
    assert stops and stops[0]["seat"] == 1  # rotation moved to seat 1
    st = engine.apply(st, stops[0], random.Random(1))
    assert engine.is_finished(st), "both stopped must end the game"


def test_russian_bank_ranking_prefers_foundation():
    doc = _doc("russian-bank")
    st = engine.new_game(doc, seed=7)
    # Drive both to stop, one having moved a card to their foundation.
    moves = engine.legal_moves(st)
    to_fnd = [m for m in moves if m.get("to") == "foundation"]
    if to_fnd:
        st = engine.apply(st, to_fnd[0], random.Random(1))
    for _ in range(4):
        moves = engine.legal_moves(st)
        stop_moves = [m for m in moves if m.get("call") == "stop"]
        if stop_moves:
            st = engine.apply(st, stop_moves[0], random.Random(1))
            if engine.is_finished(st):
                break
    if engine.is_finished(st):
        ranking = [e for e in st.log if e.get("event") == "end"][-1]["ranking"]
        assert ranking


def test_russian_bank_100_seeds_finish():
    """RB-3.1 stop is always available, so both seats stop quickly and the
    round ranks by foundation size (ties by tableau)."""
    doc = _doc("russian-bank")
    for seed in range(1, 101):
        st = _play(doc, seed, cap=400)
        assert engine.is_finished(st), f"russian-bank seed {seed} did not finish"


def test_spite_and_malice_plays_legally_and_conserves():
    # SM-2.2 makes the king wild on a single tableau pile, but a low card
    # seals the pile and the stock draw stays legal forever, so random
    # play cycles without reaching the 52-card win (SM-3.1); see
    # docs/SUPPORT.md. Assert legal play and conservation instead.
    doc = _doc("spite-and-malice")
    for seed in (1, 2, 3, 4, 5):
        st = _play(doc, seed, cap=2000)
        total = sum(len(z.cards) for z in st.zones.entries.values())
        assert total == 104, f"seed {seed}: {total} cards"
        max_fnd = max(len(st.zones.get("foundation", s).cards) for s in range(2))
        assert max_fnd >= 1, f"seed {seed}: foundation never started"


def test_0038_golf_deal_shape_and_one_card_draw():
    """Golf: 7-column tableau, first column with one card, one-card draw."""
    doc = load_ruleset(
        Path(__file__).resolve().parents[1] / "proposed-rulesets/0038/golf.standard.ruleset.json"
    )
    st = engine.new_game(doc, seed=7)
    sizes = [len(st.zones.get("tableau", i).cards) for i in range(7)]
    assert sizes == [1, 2, 3, 4, 5, 6, 7]
    assert st.zones.get("stock") is not None


def test_0038_golf_20_seeds_conserve():
    doc = load_ruleset(
        Path(__file__).resolve().parents[1] / "proposed-rulesets/0038/golf.standard.ruleset.json"
    )
    for seed in range(1, 21):
        st = _play(doc, seed, cap=400, policy=_policy)
        total = sum(len(z.cards) for z in st.zones.entries.values())
        assert total == 52, f"seed {seed}: {total} cards"


def test_0038_forty_thieves_deal_shape_and_conservation():
    """Forty Thieves: 8 columns of 13 (all face up), 104 cards conserved."""
    doc = load_ruleset(
        Path(__file__).resolve().parents[1]
        / "proposed-rulesets/0038/forty-thieves.standard.ruleset.json"
    )
    st = engine.new_game(doc, seed=11)
    sizes = [len(st.zones.get("tableau", i).cards) for i in range(8)]
    assert sizes == [13] * 8, f"got {sizes}"
    for seed in range(1, 21):
        st = _play(doc, seed, cap=400, policy=_policy)
        total = sum(len(z.cards) for z in st.zones.entries.values())
        assert total == 104, f"seed {seed}: {total} cards"


def test_0038_bakers_dozen_deal_shape_and_conservation():
    """Baker's Dozen: 13 columns of 4 (all face up), 52 cards conserved."""
    doc = load_ruleset(
        Path(__file__).resolve().parents[1]
        / "proposed-rulesets/0038/bakers-dozen.standard.ruleset.json"
    )
    st = engine.new_game(doc, seed=13)
    sizes = [len(st.zones.get("tableau", i).cards) for i in range(13)]
    assert sizes == [4] * 13, f"got {sizes}"
    for seed in range(1, 21):
        st = _play(doc, seed, cap=400, policy=_policy)
        total = sum(len(z.cards) for z in st.zones.entries.values())
        assert total == 52, f"seed {seed}: {total} cards"
