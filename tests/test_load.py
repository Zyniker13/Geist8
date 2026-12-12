"""Tests for ruleset loading and overlay application."""

import json
from pathlib import Path

import pytest

from parlorlab.load import (
    LoadError,
    apply_overlay,
    initial_deck,
    load_overlay,
    load_ruleset,
    new_state,
)

ROOT = Path(__file__).resolve().parent.parent
from parlorlab.paths import INPUTS  # noqa: E402


def test_load_all_snapshot_rulesets() -> None:
    for p in sorted((INPUTS / "rulesets").glob("*.ruleset.json")):
        doc = load_ruleset(p)
        assert doc["id"]
        assert isinstance(doc["phases"], list) and doc["phases"]


def test_load_all_snapshot_overlays() -> None:
    for p in sorted(INPUTS.rglob("*.house.json")) + sorted(INPUTS.rglob("*.variant.json")):
        doc = load_overlay(p)
        assert doc["extends"]


def test_bad_format_rejected(tmp_path: Path) -> None:
    p = tmp_path / "x.json"
    p.write_text(json.dumps({"format": "other/1"}))
    with pytest.raises(LoadError):
        load_ruleset(p)


def test_missing_key_rejected(tmp_path: Path) -> None:
    doc = json.loads((INPUTS / "examples" / "hearts.standard.ruleset.json").read_text())
    del doc["phases"]
    p = tmp_path / "x.json"
    p.write_text(json.dumps(doc))
    with pytest.raises(LoadError):
        load_ruleset(p)


def test_initial_deck_and_state() -> None:
    doc = load_ruleset(INPUTS / "examples" / "hearts.standard.ruleset.json")
    assert len(initial_deck(doc)) == 52
    state = new_state(doc)
    assert state.num_seats == 4
    assert state.num_teams == 4  # hearts: no teams
    assert state.options["passCount"] == 3
    assert state.vars["seat"]["score"] == {0: 0, 1: 0, 2: 0, 3: 0}
    assert state.vars["deal"]["heartsBroken"] == {0: False}


def test_team_state_spades() -> None:
    doc = load_ruleset(INPUTS / "rulesets" / "spades.standard.ruleset.json")
    state = new_state(doc)
    assert state.num_teams == 2
    assert set(state.vars["team"]["score"].keys()) == {0, 1}


def test_bad_player_count_rejected() -> None:
    doc = load_ruleset(INPUTS / "examples" / "hearts.standard.ruleset.json")
    with pytest.raises(LoadError):
        new_state(doc, num_players=3)


def test_house_overlay_options() -> None:
    base = load_ruleset(INPUTS / "examples" / "hearts.standard.ruleset.json")
    overlay = load_overlay(INPUTS / "examples" / "hearts.house-example.house.json")
    merged = apply_overlay(base, overlay)
    assert merged["id"] == base["id"]
    opts = {o["id"]: o["default"] for o in merged["options"]}
    assert opts["jackOfDiamonds"] is True
    assert opts["passSchedule"] == "leftRightAcross"
    assert opts["target"] == 50
    # base unchanged
    base_opts = {o["id"]: o["default"] for o in base["options"]}
    assert base_opts["jackOfDiamonds"] is False


def test_chicago_variant_patch_ops() -> None:
    base = load_ruleset(INPUTS / "examples" / "contract-bridge.rubber.ruleset.json")
    overlay = load_overlay(INPUTS / "examples" / "contract-bridge.chicago.variant.json")
    merged = apply_overlay(base, overlay)
    assert merged["end"]["when"] == "match.dealsPlayed == 4"
    assert any(r["id"] == "BRG-C.1" for r in merged["rules"])
    assert {o["id"]: o["default"] for o in merged["options"]}["passOut"] == "redealSameDealer"
    assert "dealsPlayed" in merged["vars"]
