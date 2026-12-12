"""Tests for the playtester (Milestone 7): score capture, rule coverage,
and the playtest_ruleset driver."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from parlorlab.engine import apply, is_finished, legal_moves, new_game
from parlorlab.playtest import (
    RuleRecorder,
    _capture_scores,
    _declared_rules,
    _phase_effect_list,
    _phase_scores,
    _Runner,
    _touches_score,
    playtest_ruleset,
)

REPO = Path(__file__).resolve().parents[1]
from parlorlab.paths import INPUTS  # noqa: E402

RULESETS = INPUTS / "rulesets"
EXAMPLES = INPUTS / "examples"


def _load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text())


# --- score capture ---------------------------------------------------------


class _Stub:
    """Duck-typed state: _capture_scores only reads .vars."""

    def __init__(self, vars: dict[str, Any]) -> None:
        self.vars = vars


def test_capture_scores_reads_seat_scoped_vars() -> None:
    state = _Stub({"seat": {"score": {0: 5, 1: 3}}, "match": {}})
    got = _capture_scores(state, ["score"])  # type: ignore[arg-type]
    assert got == {"score[0]": 5, "score[1]": 3}


def test_capture_scores_falls_back_to_match_scope() -> None:
    state = _Stub({"match": {"score": {0: 7}}})
    got = _capture_scores(state, ["score"])  # type: ignore[arg-type]
    assert got == {"score": 7}


def test_phase_scores_finds_params_award() -> None:
    doc = _load(EXAMPLES / "cribbage.six-card.ruleset.json")
    # the pegging phase awards match.score via params.award
    assert any(_phase_scores(i, doc) for i in range(len(doc["phases"])))


def test_phase_scores_sees_go_effect() -> None:
    doc = _load(EXAMPLES / "cribbage.six-card.ruleset.json")
    peg = doc["phases"][3]
    assert any(_touches_score(e) for e in _phase_effect_list(peg))


# --- rule coverage ---------------------------------------------------------


def test_recorder_sees_effects_with_rule_tags() -> None:
    rec = RuleRecorder()
    rec.install()
    try:
        from parlorlab.load import load_ruleset
        from parlorlab.playtest import _Runner

        doc = load_ruleset(str(EXAMPLES / "hearts.standard.ruleset.json"))
        r = _Runner(doc, 1, 400)
        r.run()
        assert r.rule_rec.seen == {"HRT-4.3"}, r.rule_rec.seen
    finally:
        rec.uninstall()


def test_rule_tags_declared_in_document_are_enumerable() -> None:
    doc = _load(RULESETS / "war.standard.ruleset.json")
    declared = _declared_rules(doc)
    assert declared == {"WR-1.1", "WR-2.1", "WR-2.2", "WR-2.3", "WR-4.1"}


# --- the driver ------------------------------------------------------------


def test_playtest_ruleset_clean_ruleset_finishes() -> None:
    findings, stats = playtest_ruleset(
        RULESETS / "sevens.standard.ruleset.json", games=4, seed=3, max_moves=400
    )
    assert stats["finished"] == stats["games"]
    assert not findings


def test_playtest_ruleset_reports_coverage() -> None:
    findings, stats = playtest_ruleset(
        RULESETS / "sevens.standard.ruleset.json", games=2, seed=3, max_moves=400
    )
    assert stats["finished"] == stats["games"]
    assert stats["rules_total"] >= 1
    assert isinstance(stats["rules_missing"], list)


# --- exceptions are real rulesets ------------------------------------------


def test_exception_ids_are_actual_ruleset_ids() -> None:
    """EXCEPTION_IDS members must match ruleset doc ids exactly.

    A stale name silently stops getting the short bound and reappears as
    a 20k-move end-bound finding (that bug shipped once).
    """
    from parlorlab import playtest as pt

    ids = {
        _load(p)["id"]
        for p in sorted(RULESETS.glob("*.ruleset.json"))
        + sorted(EXAMPLES.glob("*.ruleset.json"))
        + sorted((REPO / "proposed-rulesets").glob("*/*.ruleset.json"))
    }
    stale = pt.EXCEPTION_IDS - ids
    assert not stale, f"EXCEPTION_IDS names no ruleset: {sorted(stale)}"
    assert pt.EXCEPTION_IDS <= ids


# --- card conservation ------------------------------------------------------


def _total_cards(doc: dict[str, Any], state: Any) -> int:
    """Every card in every zone instance of the state."""
    return sum(len(zone.cards) for zone in state.zones.entries.values())


def _deck_size(doc: dict[str, Any]) -> int:
    """The ruleset's full deck size (base cards, minus removed, times copies)."""
    from parlorlab.state import deck_cards

    return len(deck_cards(doc.get("deck", {})))


def test_golf_swap_conserves_cards() -> None:
    """GLF-3.1: a swap moves the drawn card into the layout and the swapped-out
    card to the discard — one card in, one out, total stays at 52."""
    doc = _load(RULESETS / "golf.standard.ruleset.json")
    state = new_game(doc, seed=1)
    moves = legal_moves(state)
    swap = next(m for m in moves if "swap" in m)
    state = apply(state, swap)
    assert _total_cards(doc, state) == 52, "swap minted or lost a card"


def test_cribbage_pegging_conserves_cards() -> None:
    """CRB-4.1: a pegged card leaves the hand and is held once — the shared
    count run and the seat's pegged record must not double it."""
    doc = _load(EXAMPLES / "cribbage.six-card.ruleset.json")
    state = new_game(doc, seed=7)
    # Drive the discards to reach the pegging phase.
    for _ in range(30):
        if state.ruleset["phases"][state.phase_index].get("id") == "pegging":
            break
        ms = legal_moves(state)
        state = apply(state, ms[0])
    assert state.ruleset["phases"][state.phase_index].get("id") == "pegging"
    ms = legal_moves(state)
    play = next(m for m in ms if "play" in m)
    state = apply(state, play)
    assert _total_cards(doc, state) == 52, "pegging minted or lost a card"


def test_euchre_round2_name_skips_pickup() -> None:
    """When round-2 nameTrump burns the upcard via its `before` effect, the
    pickup phase's `when: zone('upcard').size() == 1` is false — the engine
    must skip the phase instead of wedging with no legal moves (EUC-2.2).
    Driven through the playtester so the move policy matches the sweep."""
    doc = _load(EXAMPLES / "euchre.standard.ruleset.json")
    # Seeds the 1,000-game sweep found wedged in the pickup phase.
    for seed in (15, 24, 34, 235):
        r = _Runner(doc, seed, 20000)
        rec = r.run()
        assert rec.finished, (
            f"euchre seed {seed} wedged: {r.fault} "
            f"(stuck phase {doc['phases'][r.state.phase_index].get('id')})"
        )


def test_playtest_full_deal_conservation_all_families() -> None:
    """The conservation check holds across whole deals for every mechanic
    family represented in the corpus."""
    cases = [
        (RULESETS / "war.standard.ruleset.json", 3000),
        (RULESETS / "golf.standard.ruleset.json", 3000),
        (EXAMPLES / "cribbage.six-card.ruleset.json", 4000),
        (RULESETS / "scopa.standard.ruleset.json", 3000),
    ]
    for path, cap in cases:
        doc = _load(path)
        state = new_game(doc, seed=5)
        for _ in range(cap):
            if is_finished(state):
                break
            ms = legal_moves(state)
            if not ms:
                break
            state = apply(state, ms[0])
        assert _total_cards(doc, state) == _deck_size(doc), f"{path.stem} lost or minted cards"
