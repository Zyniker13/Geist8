"""Tests for the playtester (Milestone 7): score capture, rule coverage,
and the playtest_ruleset driver."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from parlorlab.playtest import (
    RuleRecorder,
    _capture_scores,
    _declared_rules,
    _phase_effect_list,
    _phase_scores,
    _touches_score,
    playtest_ruleset,
)

REPO = Path(__file__).resolve().parents[1]
RULESETS = REPO / "inputs" / "rulesets"
EXAMPLES = REPO / "inputs" / "examples"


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
        for p in sorted(RULESETS.glob("*.ruleset.json")) + sorted(EXAMPLES.glob("*.ruleset.json"))
    }
    stale = pt.EXCEPTION_IDS - ids
    assert not stale, f"EXCEPTION_IDS names no ruleset: {sorted(stale)}"
    assert pt.EXCEPTION_IDS <= ids
