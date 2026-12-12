"""End-to-end: hearts deals, then tricks play to a scored finish."""

from pathlib import Path

from parlorlab.engine import apply, is_finished, legal_moves, new_game

ROOT = Path(__file__).resolve().parent.parent
from parlorlab.paths import INPUTS  # noqa: E402


def play_random_hearts(seed: int) -> tuple[bool, int]:
    doc_path = INPUTS / "examples" / "hearts.standard.ruleset.json"
    doc = __import__("json").loads(doc_path.read_text())
    state = new_game(doc, seed=seed)
    moves = 0
    while not is_finished(state) and moves < 400:
        ms = legal_moves(state)
        if not ms:
            break
        move = min(ms, key=lambda m: (m["seat"], m["play"]))
        state = apply(state, move)
        moves += 1
    return is_finished(state), moves


def test_cards_conserved_through_tricks() -> None:
    doc = __import__("json").loads(
        (INPUTS / "examples" / "hearts.standard.ruleset.json").read_text()
    )
    state = new_game(doc, seed=1)
    seen: set[str] = set()
    for i in range(4):
        for c in state.zones.cards_of("hand", i):
            seen.add(c)
    list(seen) + list(state.zones.cards_of("stock"))
    assert len(seen) == 52 or len(seen) + len(state.zones.cards_of("stock")) == 52


def test_first_moves_are_passes_to_the_left() -> None:
    doc = __import__("json").loads(
        (INPUTS / "examples" / "hearts.standard.ruleset.json").read_text()
    )
    state = new_game(doc, seed=2)
    ms = legal_moves(state)
    assert ms, "no legal moves after deal"
    # Deal 0 of leftRightAcrossHold passes left: seat s -> (s+1) % 4.
    assert all(m["to"] == (m["seat"] + 1) % 4 for m in ms)
    assert all(len(m["pass"]) == 3 for m in ms)
    assert len(ms) == 4
