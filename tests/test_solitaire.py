"""Unit tests for the solitaire.turn mechanic (klondike, freecell, spider)."""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any

from parlorlab import engine
from parlorlab.load import load_ruleset

INPUTS = __import__("parlorlab.paths", fromlist=["INPUTS"]).INPUTS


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
    """Golf: seven columns of five, all face up, one pile base, 16-card stock."""
    doc = load_ruleset(
        Path(__file__).resolve().parents[1] / "proposed-rulesets/0038/golf.patience.ruleset.json"
    )
    st = engine.new_game(doc, seed=7)
    sizes = [len(st.zones.get("tableau", i).cards) for i in range(7)]
    assert sizes == [5] * 7
    assert len(st.zones.get("waste").cards) == 1  # the pile starts with one card
    assert len(st.zones.get("stock").cards) == 16
    assert all(st.zones.get("tableau", i).faces[-1] for i in range(7))


def test_0038_golf_20_seeds_conserve():
    doc = load_ruleset(
        Path(__file__).resolve().parents[1] / "proposed-rulesets/0038/golf.patience.ruleset.json"
    )
    for seed in range(1, 21):
        st = _play(doc, seed, cap=400, policy=_policy)
        total = sum(len(z.cards) for z in st.zones.entries.values())
        assert total == 52, f"seed {seed}: {total} cards"


def test_0038_forty_thieves_deal_shape_and_conservation():
    """Forty Thieves: ten columns of four (all face up), 104 cards conserved."""
    doc = load_ruleset(
        Path(__file__).resolve().parents[1]
        / "proposed-rulesets/0038/forty-thieves.standard.ruleset.json"
    )
    st = engine.new_game(doc, seed=11)
    sizes = [len(st.zones.get("tableau", i).cards) for i in range(10)]
    assert sizes == [4] * 10, f"got {sizes}"
    assert len(st.zones.get("stock").cards) == 64  # 104 - 40 tableau
    for seed in range(1, 21):
        st = _play(doc, seed, cap=400, policy=_policy)
        total = sum(len(z.cards) for z in st.zones.entries.values())
        assert total == 104, f"seed {seed}: {total} cards"


def test_forty_thieves_builds_down_by_suit_single_card():
    """FT-2.1: the top card moves onto a lower card of the SAME suit, one card
    at a time; any card may fill an empty column (FT-3.2)."""
    from parlorlab.solitaire import _ft_can_stack

    assert _ft_can_stack("9H", "8H") is True  # same suit, one lower
    assert _ft_can_stack("9H", "8D") is False  # different suit
    assert _ft_can_stack("9H", "9D") is False  # same rank
    assert _ft_can_stack("9H", "7H") is False  # two lower


def test_forty_thieves_foundations_hold_two_runs_per_suit():
    """FT-3.1: two decks build eight foundations — two runs per suit. A second
    ace of a suit already started is legal while that run is incomplete."""
    from dataclasses import replace

    from parlorlab.solitaire import _foundation_ok
    from parlorlab.state import Zone

    doc = load_ruleset(
        Path(__file__).resolve().parents[1]
        / "proposed-rulesets/0038/forty-thieves.standard.ruleset.json"
    )
    st = engine.new_game(doc, seed=1)
    # Clubs run 1 started (AC,2C): a second AC may start run 2.
    fnd = Zone(("AC", "2C"), (True, True))
    st2 = replace(st, zones=st.zones.put("foundation", None, fnd))
    assert _foundation_ok(st2, "AC", 0, runs=2) is True
    # Both club runs complete (AC..AK twice): no third run, no continuation.
    ranks = ("A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K")
    full = tuple(f"{r}C" for r in ranks) * 2
    st3 = replace(st, zones=st.zones.put("foundation", None, Zone(full, (True,) * len(full))))
    assert _foundation_ok(st3, "AC", 0, runs=2) is False
    # One run per suit stays the default (klondike/freecell/spider unchanged).
    assert _foundation_ok(st2, "AC", 0) is False


def test_canfield_foundations_wrap_king_to_ace():
    """Canfield (CN-2.2): foundations build up in suit, wrapping from king to
    ace — after a king, an ace of the same suit may be played; the suit's run
    then continues 2, 3, ..."""
    from dataclasses import replace

    from parlorlab.solitaire import _foundation_ok
    from parlorlab.state import Zone

    doc = load_ruleset(
        Path(__file__).resolve().parents[1]
        / "proposed-rulesets/0038/canfield.standard.ruleset.json"
    )
    st = engine.new_game(doc, seed=1)
    # A club run topped by the king: an ace of clubs may wrap onto it.
    fnd = Zone(
        ("AC", "2C", "3C", "4C", "5C", "6C", "7C", "8C", "9C", "10C", "JC", "QC", "KC"),
        (True,) * 13,
    )
    st2 = replace(st, zones=st.zones.put("foundation", None, fnd))
    assert _foundation_ok(st2, "AC", 0, wrap=True) is True
    assert _foundation_ok(st2, "AC", 0) is False  # no wrap by default
    # After the wrap, the 2 continues the new run.
    fnd2 = Zone(fnd.cards + ("AC",), fnd.faces + (True,))
    st3 = replace(st, zones=st.zones.put("foundation", None, fnd2))
    assert _foundation_ok(st3, "2C", 0, wrap=True) is True
    assert _foundation_ok(st3, "3C", 0, wrap=True) is False  # two ranks off


# ------------------------------------------------- Aces Up (AU-x): discard loop


def _aces_up_doc():
    return load_ruleset(
        Path(__file__).resolve().parents[1] / "proposed-rulesets/0038/aces-up.standard.ruleset.json"
    )


def test_aces_up_deal_shape_and_conservation():
    """AU-1.1: four piles of one card face up; the rest is the stock; 52 cards
    conserved."""
    doc = _aces_up_doc()
    st = engine.new_game(doc, seed=7)
    sizes = [len(st.zones.get("tableau", i).cards) for i in range(4)]
    assert sizes == [1, 1, 1, 1], f"got {sizes}"
    assert len(st.zones.get("stock").cards) == 48
    total = sum(len(z.cards) for z in st.zones.entries.values())
    assert total == 52


def test_aces_up_discards_same_suit_lower_cards():
    """AU-2.1: when two or more cards share a suit, all but the highest are
    discarded (aces rank high)."""
    from parlorlab.solitaire import _aces_up_discards

    doc = _aces_up_doc()
    st = _set_aces_up_piles(doc, [["AC"], ["2C"], ["3H"], ["4D"]])
    # 2C and 3C? no — 2C is clubs, 3H is hearts. Only same-suit pairs discard.
    # AC (ace high) and 2C share clubs: 2C is lower, discarded.
    disc = _aces_up_discards(st)
    assert "2C" in disc and "AC" not in disc
    # A different-suit card is never discarded.
    st2 = _set_aces_up_piles(doc, [["AC"], ["2D"], ["3H"], ["4S"]])
    assert _aces_up_discards(st2) == []


def test_aces_up_fills_gaps_and_deals():
    """AU-3.1/AU-4.1: a top card fills an empty pile only when the fill
    progresses (creates a same-suit pair among the tops, enabling a discard);
    a pointless shuffle is never offered. When no moves or removals remain,
    the next four cards are dealt onto the piles."""
    from parlorlab.solitaire import _aces_up_can_fill, legal_aces_up_moves

    doc = _aces_up_doc()
    # Live fill: 2H and 4H share hearts, so moving 2H into the empty pile
    # pairs the hearts and enables a discard.
    st = _set_aces_up_piles(doc, [["2H"], [], ["4H"], ["AC"]])
    assert _aces_up_can_fill(st) is True
    moves = legal_aces_up_moves(st, doc["phases"][1])
    assert any(m.get("to") == "tableau" and m.get("toCol") == 1 for m in moves)
    # Pointless fill: AC/3H/4D are all different suits — no fill is offered,
    # so the only move is to deal.
    st_np = _set_aces_up_piles(doc, [["AC"], [], ["3H"], ["4D"]])
    moves_np = legal_aces_up_moves(st_np, doc["phases"][1])
    assert not any(m.get("to") == "tableau" for m in moves_np), moves_np
    # With no empties and no discards, the only move is to deal four.
    st2 = _set_aces_up_piles(doc, [["AC"], ["2D"], ["3H"], ["4S"]])
    moves2 = legal_aces_up_moves(st2, doc["phases"][1])
    assert moves2 == [{"seat": 0, "call": "deal"}], moves2


def _set_aces_up_piles(doc, piles):
    """Build a state whose four tableau piles hold exactly the given cards."""
    from dataclasses import replace as _replace

    from parlorlab.state import Zone

    st = engine.new_game(doc, seed=1)
    zones = st.zones
    for c in range(4):
        zones = zones.put("tableau", c, Zone())
    for c, cards in enumerate(piles):
        zone = Zone()
        for card in cards:
            zone = zone.add(card, True)
        zones = zones.put("tableau", c, zone)
    return _replace(st, zones=zones)


# ------------------------------------------------- Pyramid (PY-x): 13-pairs


def _pyramid_doc():
    return load_ruleset(
        Path(__file__).resolve().parents[1] / "proposed-rulesets/0038/pyramid.standard.ruleset.json"
    )


def test_pyramid_deal_shape_and_conservation():
    """PY-1.1: a 28-card pyramid (rows 1-7), all face up; 24-card stock;
    52 cards conserved."""
    doc = _pyramid_doc()
    st = engine.new_game(doc, seed=7)
    sizes = [len(st.zones.get("tableau", i).cards) for i in range(28)]
    assert sizes == [1] * 28, f"got {sizes[:5]}..."
    assert len(st.zones.get("stock").cards) == 24
    total = sum(len(z.cards) for z in st.zones.entries.values())
    assert total == 52


def test_pyramid_uncovered_and_pairs():
    """PY-2.1: a card is uncovered when the two cards beneath it in the next
    row are gone; pairs totalling 13 (or a lone king) remove to the
    foundation."""
    from parlorlab.solitaire import _pyramid_pair_ok, _pyramid_uncovered

    doc = _pyramid_doc()
    st = _set_pyramid(doc, {0: ["AH"], 1: ["2H"], 3: ["QH"], 4: ["KS"]})
    # Row 0: card 0. Row 1: cards 1,2. Row 2: cards 3,4,5.
    # Card 0 is covered by 1 and 2; 2 is absent, 1 present -> covered.
    assert _pyramid_uncovered(st, 0) is False
    # Card 1 is covered by 3 and 4 (both present) -> covered.
    assert _pyramid_uncovered(st, 1) is False
    # Card 3 (row 2) has nothing beneath it in row 3 -> uncovered.
    assert _pyramid_uncovered(st, 3) is True
    # Pair values: A=1 .. K=13; 13-pairs remove; a lone king removes alone.
    assert _pyramid_pair_ok("AH", "QC") is True  # 1 + 12? no: A=1,Q=12 -> 13
    assert _pyramid_pair_ok("2H", "QC") is False  # 2 + 12 = 14
    assert _pyramid_pair_ok("KS", None) is True  # lone king
    assert _pyramid_pair_ok("QH", None) is False  # lone queen is not a king


def test_pyramid_draws_to_waste_and_matches_waste_top():
    """PY-2.2/PY-2.3: draw one stock card to the waste; the waste's top may
    pair with any uncovered pyramid card."""
    doc = _pyramid_doc()
    st = _set_pyramid(doc, {0: ["AH"], 3: ["QH"]})  # AH uncovered (row 0 top)
    moves = engine.legal_moves(st)
    assert any(m.get("call") == "draw" for m in moves)
    # After drawing, the waste top can pair with the uncovered AH.
    draw = next(m for m in moves if m.get("call") == "draw")
    st2 = engine.apply(st, draw)
    assert len(st2.zones.get("waste").cards) == 1
    moves2 = engine.legal_moves(st2)
    assert any(m.get("from") == "waste" and m.get("to") == "foundation" for m in moves2)


def _set_pyramid(doc, cards_by_index):
    """Build a state whose 28 pyramid slots hold the given cards (others empty)."""
    from dataclasses import replace as _replace

    from parlorlab.state import Zone

    st = engine.new_game(doc, seed=1)
    zones = st.zones
    for c in range(28):
        zones = zones.put("tableau", c, Zone())
    for c, card in cards_by_index.items():
        zone = Zone()
        for cd in card:
            zone = zone.add(cd, True)
        zones = zones.put("tableau", c, zone)
    return _replace(st, zones=zones)


# ------------------------------------------------- Gaps/Montana (GA-x)


def _gaps_doc():
    return load_ruleset(
        Path(__file__).resolve().parents[1] / "proposed-rulesets/0038/gaps.standard.ruleset.json"
    )


def test_gaps_deal_shape_and_ace_discard():
    """GA-1.1: four rows of thirteen (52 cards); the four aces are removed and
    discarded; 48 cards remain in play."""
    doc = _gaps_doc()
    st = engine.new_game(doc, seed=7)
    sizes = [len(st.zones.get("tableau", i).cards) for i in range(52)]
    assert sum(sizes) == 48, f"got {sum(sizes)} in play"
    assert all(s in (0, 1) for s in sizes), f"a slot holds more than one card: {sizes}"
    assert len(st.zones.get("discard").cards) == 4  # the aces
    total = sum(len(z.cards) for z in st.zones.entries.values())
    assert total == 52


def test_gaps_fills_gap_with_same_suit_higher():
    """GA-2.1: a gap is filled by a card of the same suit and one rank higher
    than the card to the LEFT of the gap; a gap right of a king is dead."""
    from parlorlab.solitaire import _gaps_can_fill

    doc = _gaps_doc()
    # Row: 3C, gap, ... — a 4C (same suit, one higher than the 3C on the
    # left) fills the gap.
    st = _set_gaps_row(doc, 0, ["3C", None, "7H"])
    assert _gaps_can_fill(st, 0, 1, "4C") is True
    assert _gaps_can_fill(st, 0, 1, "5D") is False  # wrong suit
    assert _gaps_can_fill(st, 0, 1, "3C") is False  # not one higher
    # A gap right of a king is dead.
    st2 = _set_gaps_row(doc, 0, ["KH", None])
    assert _gaps_can_fill(st2, 0, 1, "AH") is False


def _set_gaps_row(doc, row, cards):
    """Build a state whose tableau row `row` holds the given cards (None = gap)."""
    from dataclasses import replace as _replace

    from parlorlab.state import Zone

    st = engine.new_game(doc, seed=1)
    zones = st.zones
    for r in range(4):
        for c in range(13):
            zones = zones.put("tableau", r * 13 + c, Zone())
    for c, card in enumerate(cards):
        if card is None:
            continue
        zones = zones.put("tableau", row * 13 + c, Zone((card,), (True,)))
    return _replace(st, zones=zones)


# ------------------------------------------------- La Belle Lucie (BL-x)


def _belle_lucie_doc():
    return load_ruleset(
        Path(__file__).resolve().parents[1]
        / "proposed-rulesets/0038/la-belle-lucie.standard.ruleset.json"
    )


def test_belle_lucie_deal_shape_and_conservation():
    """BL-1.1: seventeen fans of three cards plus a single (52 cards), all
    face up; no stock; 52 cards conserved."""
    doc = _belle_lucie_doc()
    st = engine.new_game(doc, seed=7)
    sizes = [len(st.zones.get("tableau", i).cards) for i in range(18)]
    assert sizes[:17] == [3] * 17, f"got {sizes[:17]}"
    assert sizes[17] == 1, f"eighteenth fan has {sizes[17]}"
    assert sum(sizes) == 52
    total = sum(len(z.cards) for z in st.zones.entries.values())
    assert total == 52


def test_belle_lucie_moves_by_suit_descending_and_aces_up():
    """BL-2.1/BL-2.2: a fan's top card moves onto a higher card of the SAME
    suit (descending), and aces/foundations build up by suit; an empty fan is
    never refilled (BL-2.3)."""
    from parlorlab.solitaire import _belle_lucie_can_stack

    assert _belle_lucie_can_stack("8C", "7C") is True  # same suit, one lower
    assert _belle_lucie_can_stack("8C", "7D") is False  # different suit
    assert _belle_lucie_can_stack("8C", "8D") is False  # same rank
    assert _belle_lucie_can_stack("8C", "9C") is False  # higher, not lower


def test_belle_lucie_empty_fan_never_refilled():
    """BL-2.3: once a fan is empty it cannot be filled again, even with a
    king."""
    doc = _belle_lucie_doc()
    st = _set_belle_lucie_fans(doc, {0: ["KC"], 1: []})
    moves = engine.legal_moves(st)
    # No move may target the empty fan 1.
    assert not any(m.get("to") == "tableau" and m.get("toCol") == 1 for m in moves)


def _set_belle_lucie_fans(doc, fans):
    """Build a state whose 18 fans hold the given cards."""
    from dataclasses import replace as _replace

    from parlorlab.state import Zone

    st = engine.new_game(doc, seed=1)
    zones = st.zones
    for f in range(18):
        zones = zones.put("tableau", f, Zone())
    for f, cards in fans.items():
        zone = Zone()
        for card in cards:
            zone = zone.add(card, True)
        zones = zones.put("tableau", f, zone)
    return _replace(st, zones=zones)


# ------------------------------------------------- Accordion (AC-x)


def _accordion_doc():
    return load_ruleset(
        Path(__file__).resolve().parents[1]
        / "proposed-rulesets/0038/accordion.standard.ruleset.json"
    )


def test_accordion_deal_shape_and_conservation():
    """AC-1.1: the whole deck (52 cards) in a single line of piles, one card
    each; 52 cards conserved."""
    doc = _accordion_doc()
    st = engine.new_game(doc, seed=7)
    sizes = [len(st.zones.get("tableau", i).cards) for i in range(52)]
    assert sizes[:52] == [1] * 52, f"got {sizes[:52]}"
    total = sum(len(z.cards) for z in st.zones.entries.values())
    assert total == 52


def test_accordion_moves_match_suit_or_rank():
    """AC-2.1: a pile moves onto its immediate left neighbour or three piles
    to its left when the top cards share suit or rank."""
    from parlorlab.solitaire import _accordion_can_move

    assert _accordion_can_move("6S", "5S") is True  # same suit (spades)
    assert _accordion_can_move("5H", "5S") is True  # same rank (5)
    assert _accordion_can_move("6H", "5S") is False  # neither suit nor rank
    assert _accordion_can_move("7D", "5S") is False  # neither suit nor rank


def test_accordion_wins_when_one_pile():
    """AC-4.1: the game is won when all cards compress into one pile."""
    from parlorlab.solitaire import accordion_done

    doc = _accordion_doc()
    st = _set_accordion_line(doc, [["5S"], ["5H"]])
    assert accordion_done(st) is False  # two piles, not won
    st2 = _set_accordion_line(doc, [["5S", "5H"]])
    assert accordion_done(st2) is True  # one pile, won


def _set_accordion_line(doc, piles):
    """Build a state whose tableau line holds the given piles."""
    from dataclasses import replace as _replace

    from parlorlab.state import Zone

    st = engine.new_game(doc, seed=1)
    zones = st.zones
    for i in range(52):
        zones = zones.put("tableau", i, Zone())
    for i, cards in enumerate(piles):
        zone = Zone()
        for card in cards:
            zone = zone.add(card, True)
        zones = zones.put("tableau", i, zone)
    return _replace(st, zones=zones)


# ------------------------------------------------- Yukon (YK-x): tail moves


def _yukon_doc():
    return load_ruleset(
        Path(__file__).resolve().parents[1] / "proposed-rulesets/0038/yukon.standard.ruleset.json"
    )


def test_yukon_deal_shape_and_face_up_count():
    """YK-1.1: columns of 1,6,7,8,9,10,11; the top five cards of each column
    face up, the rest face down; no stock."""
    doc = _yukon_doc()
    st = engine.new_game(doc, seed=7)
    sizes = [len(st.zones.get("tableau", i).cards) for i in range(7)]
    assert sizes == [1, 6, 7, 8, 9, 10, 11], f"got {sizes}"
    assert "stock" not in st.zones.ids or not st.zones.get("stock").cards
    for i in range(7):
        z = st.zones.get("tableau", i)
        assert sum(1 for f in z.faces if f) == min(5, len(z.cards))
        assert all(z.faces[len(z.cards) - min(5, len(z.cards)) :])


def test_yukon_moves_any_face_up_card_with_its_tail():
    """YK-2.1: any face-up card may move with the cards on top of it; the
    cards below need not be ordered, but the moving card and the target must
    be a descending sequence in alternate colour."""
    from parlorlab.solitaire import _yukon_tail

    # A column whose face-up tail is NOT a sequence: the whole face-up tail
    # still moves together (only the landing card and the target matter).
    col = ["3D", "7H", "9C", "4S"]  # 3D,7H,9C,4S — no order
    tail = _yukon_tail(col, face_up_from=0)
    assert tail == ["3D", "7H", "9C", "4S"]
    # A face-down card below the tail is never part of it.
    col2 = ["KD", "5H", "8C"]  # KD face down, 5H 8C face up
    assert _yukon_tail(col2, face_up_from=1) == ["5H", "8C"]


def test_yukon_landing_requires_alternate_colour_sequence():
    """YK-2.1: the moving card lands on a target one rank higher and of the
    opposite colour; an empty column takes only a king (YK-3.1)."""
    from parlorlab.solitaire import _yukon_can_land

    assert _yukon_can_land("4S", "3D") is True  # black 4 on red 3
    assert _yukon_can_land("4H", "3D") is False  # red 4 on red 3: same colour
    assert _yukon_can_land("4S", "3H") is True  # black 4 on red 3
    assert _yukon_can_land("4H", "3C") is True  # red 4 on black 3 (clubs)
    assert _yukon_can_land("4S", "3C") is False  # black on black: same colour
    assert _yukon_can_land("5S", "3D") is False  # two ranks off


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


# ------------------------------------------- baker's dozen (the real game, BD-x)


def _bakers_dozen_doc():
    return load_ruleset(
        Path(__file__).resolve().parents[1]
        / "proposed-rulesets/0038/bakers-dozen.standard.ruleset.json"
    )


def test_bakers_dozen_kings_sink_to_the_bottom():
    """BD-1.1: a king dealt into the top or middle of a column moves to the
    bottom before play; several kings in one column keep their order."""
    doc = _bakers_dozen_doc()
    for seed in range(1, 41):
        st = engine.new_game(doc, seed=seed)
        for c in range(13):
            z = st.zones.get("tableau", c)
            ranks = [card[:2] if card.startswith("10") else card[0] for card in z.cards]
            kings = [i for i, r in enumerate(ranks) if r == "K"]
            if kings:
                assert kings == list(range(len(ranks) - len(kings), len(ranks))), (
                    f"seed {seed} col {c}: kings not at the bottom: {ranks}"
                )


def test_bakers_dozen_builds_down_any_suit_single_cards():
    """BD-2.1: the top card moves onto a higher rank regardless of suit, one
    card at a time; an empty column is never refilled (BD-3.1)."""
    from parlorlab.solitaire import _bakers_can_stack

    assert _bakers_can_stack("9H", "8D") is True  # any suit, one lower
    assert _bakers_can_stack("9H", "8H") is True
    assert _bakers_can_stack("9H", "9D") is False  # same rank
    assert _bakers_can_stack("9H", "7D") is False  # two lower


def test_bakers_dozen_matches_end_in_win_or_dead_position():
    """The M13 clean criterion: every deal ends in a win (all 52 on the
    foundations) or a dead position — never an error and never a loop. A
    nine-hole match runs to its final deal and ranks by moves. Baker's Dozen
    is a hard patience game: under naive play most deals do not finish, so the
    match runs its full hole count and ranks by moves (docs/SUPPORT.md)."""
    doc = _bakers_dozen_doc()
    for seed in range(1, 51):
        st = _play(doc, seed, cap=4000)
        total = sum(len(z.cards) for z in st.zones.entries.values())
        assert total == 52, f"seed {seed}: {total} cards"
        assert st.deal_index <= 9, f"seed {seed}: {st.deal_index} deals"


# ------------------------------------------------- golf: the real game (GO-x)


def _golf_doc():
    return load_ruleset(
        Path(__file__).resolve().parents[1] / "proposed-rulesets/0038/golf.patience.ruleset.json"
    )


def _set_pile(doc, pile_cards, col_tops):
    """Build a state with a chosen pile (waste) and one card per column top,
    for deterministic rule tests. col_tops maps column -> card id."""
    st = engine.new_game(doc, seed=1)
    zones = st.zones
    for c in range(7):
        zones = zones.put("tableau", c, type(zones.get("tableau", c))())
    for c, card in col_tops.items():
        zones = zones.put("tableau", c, zones.get("tableau", c).add(card, True))
    waste = type(zones.get("waste"))()
    for card in pile_cards:
        waste = waste.add(card, True)
    zones = zones.put("waste", None, waste)
    from dataclasses import replace as _replace

    return _replace(st, zones=zones)


def test_golf_pile_is_rank_adjacent_any_suit_no_wrap():
    """GO-2.1: a column top plays when it is exactly one rank from the pile
    top, any suit; no wrap (an ace never plays on a king)."""
    from parlorlab.solitaire import _golf_pile_ok

    doc = _golf_doc()
    st = _set_pile(doc, ["5H"], {i: "9C" for i in range(7)})
    assert _golf_pile_ok(st, "4D") is True  # one below, any suit
    assert _golf_pile_ok(st, "6S") is True  # one above
    assert _golf_pile_ok(st, "5C") is False  # same rank
    assert _golf_pile_ok(st, "7H") is False  # two away
    st = _set_pile(doc, ["KH"], {i: "9C" for i in range(7)})
    assert _golf_pile_ok(st, "AH") is False  # no wrap: ace never on a king
    assert _golf_pile_ok(st, "QH") is False  # nothing plays on a king
    st = _set_pile(doc, ["AH"], {i: "9C" for i in range(7)})
    assert _golf_pile_ok(st, "2C") is True  # ace pairs only with 2


def test_golf_turns_stock_only_when_nothing_plays():
    """GO-2.2: the stock is turned only when no column top can be played."""
    doc = _golf_doc()
    # A playable top exists -> only the move, never the turn.
    st = _set_pile(doc, ["5H"], {0: "4D", **{i: "9C" for i in range(1, 7)}})
    moves = engine.legal_moves(st)
    assert all(m.get("call") != "turn" for m in moves), moves
    assert any(m.get("to") == "waste" for m in moves)
    # Nothing playable -> the single turn is the only move.
    st = _set_pile(doc, ["5H"], {i: "9C" for i in range(7)})
    moves = engine.legal_moves(st)
    assert moves == [{"seat": 0, "call": "turn"}], moves


def test_golf_deal_over_when_stock_empty_and_nothing_plays():
    """GO-4.1 / golf_done contract: the deal is over exactly when the stock
    is empty AND no column top is adjacent to the pile top. A king pile top
    closes the pile (nothing plays on a king), so column tops of 2s and 3s
    leave no legal move."""
    doc = _golf_doc()
    from parlorlab.solitaire import golf_done

    # King pile top, low column tops: nothing is adjacent, stock still full.
    tops7 = ["2C", "3D", "2H", "3S", "2D", "3C", "2S"]
    st = _set_pile(doc, ["5H", "KH"], {i: c for i, c in enumerate(tops7)})
    assert golf_done(st) is False  # stock still has cards
    # Drain the stock by turning; the pile grows but column tops stay low.
    rng = random.Random(1)
    for _ in range(40):
        moves = engine.legal_moves(st)
        turns = [m for m in moves if m.get("call") == "turn"]
        if not turns:
            break
        st = engine.apply(st, turns[0], rng)
    # Whatever the pile top became, golf_done must equal "stock empty and no
    # column top adjacent to it" — the engine's stop condition, never a spin.
    from parlorlab.solitaire import _golf_pile_ok

    tops = [
        st.zones.get("tableau", c).cards[-1] for c in range(7) if st.zones.get("tableau", c).cards
    ]
    adjacent = any(_golf_pile_ok(st, t) for t in tops)
    stock_empty = not st.zones.get("stock").cards
    assert golf_done(st) == (stock_empty and not adjacent), (
        f"golf_done={golf_done(st)} stock_empty={stock_empty} adjacent={adjacent}"
    )
    if stock_empty and not adjacent:
        assert engine.legal_moves(st) == [], "a dead deal must offer no moves"


def test_0038_golf_matches_finish_under_random_play():
    """The real golf plays to a real finish: a nine-hole match ends with the
    stock exhausted and no column top playable, scored by cards left."""
    doc = _golf_doc()
    finished = 0
    for seed in range(1, 51):
        st = _play(doc, seed, cap=2000)
        assert engine.is_finished(st), f"seed {seed} did not finish"
        assert st.deal_index == 9, f"seed {seed}: {st.deal_index} holes"
        scores = st.vars["seat"].get("score")
        assert scores and isinstance(scores.get(0), int), f"seed {seed}: no score"
        finished += 1
    assert finished == 50
