"""Tests for scripts/playtest_doc.py rendering."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from playtest_doc import render  # noqa: E402

_RAW: dict[str, dict] = {
    "a.standard": {
        "games": 10,
        "finished": 10,
        "findings": [],
        "documented_exception": False,
        "rules_missing": [],
        "rules_total": 3,
        "phases_missing": [],
    },
    "b.standard": {
        "games": 10,
        "finished": 0,
        "findings": [],
        "documented_exception": True,
        "rules_missing": ["B-1.1"],
        "rules_total": 2,
        "phases_missing": ["deal"],
    },
    "c.standard": {
        "games": 10,
        "finished": 7,
        "findings": [
            {
                "key": "no-legal-move@9:boom in phase 3",
                "check": "no-legal-move",
                "seed": 15,
                "moves": 9,
                "detail": "boom in phase 3",
                "rule": "",
                "log_tail": [],
            },
            {
                "key": "no-legal-move@9:boom in phase 3",
                "check": "no-legal-move",
                "seed": 15,
                "moves": 9,
                "detail": "boom in phase 3",
                "rule": "",
                "log_tail": [],
            },
            {
                "key": "card-conservation@12:lost H1",
                "check": "card-conservation",
                "seed": 16,
                "moves": 12,
                "detail": "lost H1",
                "rule": "C-2.1",
                "log_tail": [],
            },
        ],
        "documented_exception": False,
        "rules_missing": ["C-9.9"],
        "rules_total": 4,
        "phases_missing": [],
    },
}


def test_table_and_verdict_counts() -> None:
    text = render(_RAW)
    assert "| a.standard | 10 | 10 | clean |" in text
    assert "| b.standard | 10 | 0 | documented exception |" in text
    assert "| c.standard | 10 | 7 | 2 finding(s) |" in text
    assert "Verdicts: 1 clean, 1 documented exception, 1 with findings." in text
    assert "3 rulesets, 30 games." in text


def test_findings_dedup_and_seed_join() -> None:
    text = render(_RAW)
    assert "### c.standard" in text
    # The duplicated key collapses to one bullet listing both seed entries.
    assert "seeds: 15, 15" in text
    assert text.count("no-legal-move@9") == 1
    assert "rule C-2.1" in text


def test_coverage_sections_only_when_missing() -> None:
    text = render(_RAW)
    assert "## Rules never reached" in text
    assert "B-1.1" in text
    assert "a.standard: 0/" not in text  # a has no gaps
    # b's phase gap listed; a has none.
    assert "- b.standard: deal" in text


def test_no_coverage_sections_when_all_clean() -> None:
    raw = {
        rid: {**entry, "rules_missing": [], "phases_missing": []}
        for rid, entry in _RAW.items()
    }
    text = render(raw)
    assert "never reached" not in text
    assert "Phases never entered" not in text
