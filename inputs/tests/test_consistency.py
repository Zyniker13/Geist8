"""Tests for scripts/consistency.py."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import consistency  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent


def base_ruleset():
    """A minimal ruleset document that passes all consistency checks."""
    return {
        "format": "parlor.ruleset/1",
        "id": "test.game",
        "game": "test",
        "kind": "base",
        "version": "1.0.0",
        "engine": ">=1.0",
        "name": {"default": "Test"},
        "summary": {"default": "A test game."},
        "classification": {
            "pagat": "outplay/trick-taking/test",
            "objective": "score-points",
            "tags": ["test"],
        },
        "sources": [
            {"id": "s", "title": "Source", "url": "https://example.com", "role": "primary"}
        ],
        "players": {"counts": [4], "default": 4, "teams": "none"},
        "deck": {"base": "french-52"},
        "orders": {"natural": ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]},
        "options": [
            {
                "id": "target",
                "type": "int",
                "min": 1,
                "max": 100,
                "default": 50,
                "label": {"default": "Target"},
                "rules": ["TST-5.1"],
            }
        ],
        "rules": [
            {"id": "TST-1.1", "text": {"default": "Each player receives 13 cards."}},
            {"id": "TST-3.1", "text": {"default": "The highest card of the led suit wins."}},
            {"id": "TST-5.1", "text": {"default": "First to the target wins."}},
        ],
        "zones": [
            {"id": "hand", "scope": "seat", "visibility": "owner"},
            {"id": "trick", "scope": "shared", "visibility": "public", "ordered": True},
            {"id": "taken", "scope": "seat", "visibility": "public"},
        ],
        "vars": {
            "score": {"scope": "seatMatch", "type": "int", "initial": "0"},
            "trump": {"scope": "deal", "type": "suit?", "initial": "null"},
        },
        "defs": {},
        "setup": {"firstDealer": "randomCut", "dealerRotation": "left"},
        "phases": [
            {
                "id": "deal",
                "mechanic": "deal",
                "rule": "TST-1.1",
                "params": {"packets": [{"to": "hand", "each": 13}]},
            },
            {
                "id": "play",
                "mechanic": "trick-play",
                "params": {
                    "tricks": 13,
                    "trump": "deal.trump",
                    "order": "natural",
                    "firstLeader": "dealer",
                    "onTrickEnd": [
                        {
                            "move": {
                                "from": "trick",
                                "to": "taken",
                                "toSeat": "trick.winner",
                                "cards": "all",
                            }
                        }
                    ],
                },
            },
            {
                "id": "score",
                "mechanic": "score",
                "rule": "TST-5.1",
                "params": {
                    "effects": [
                        {"forEach": "seat", "do": [{"add": "match.score[s]", "value": "1"}]}
                    ]
                },
            },
        ],
        "end": {
            "check": "afterDeal",
            "when": "seats().exists(s, match.score[s] >= options.target)",
            "rank": "descending(match.score)",
            "ties": "shared",
            "rule": "TST-5.1",
        },
        "display": {"layout": "fourAround"},
        "ai": {"profile": "generic", "params": {}},
    }


def errors_for(doc):
    errors = []
    consistency.check_ruleset(doc, errors)
    return errors


def test_valid_document_has_no_errors():
    assert errors_for(base_ruleset()) == []


def test_duplicate_zone_id():
    doc = base_ruleset()
    doc["zones"].append({"id": "hand", "scope": "shared", "visibility": "public"})
    assert any("duplicate zone id" in e for e in errors_for(doc))


def test_unknown_zone_reference():
    doc = base_ruleset()
    doc["phases"][1]["params"]["trump"] = "zone('nope')[0]"
    assert any("unknown zone 'nope'" in e for e in errors_for(doc))


def test_unknown_option_reference():
    doc = base_ruleset()
    doc["end"]["when"] = "match.score[0] >= options.missing"
    assert any("unknown option 'options.missing'" in e for e in errors_for(doc))


def test_unknown_rule_reference():
    doc = base_ruleset()
    doc["phases"][0]["rule"] = "TST-9.9"
    assert any("unknown rule 'TST-9.9'" in e for e in errors_for(doc))


def test_option_rule_reference_checked():
    doc = base_ruleset()
    doc["options"][0]["rules"] = ["TST-8.8"]
    assert any("unknown rule 'TST-8.8'" in e for e in errors_for(doc))


def test_unknown_next_phase():
    doc = base_ruleset()
    doc["phases"][0]["next"] = "nowhere"
    assert any("unknown phase 'nowhere'" in e for e in errors_for(doc))


def test_unreachable_phase():
    doc = base_ruleset()
    doc["phases"][0]["next"] = "score"  # skips play
    assert any("phase 'play' is unreachable" in e for e in errors_for(doc))


def test_deal_exceeds_deck_size():
    doc = base_ruleset()
    doc["phases"][0]["params"]["packets"] = [{"to": "hand", "each": 14}]
    assert any("deals 56 cards" in e and "deck has 52" in e for e in errors_for(doc))


def test_deal_count_packet_exceeds_deck():
    doc = base_ruleset()
    doc["phases"][0]["params"]["packets"] = [
        {"to": "hand", "each": 13},
        {"to": "trick", "count": 1},
    ]
    assert any("deals 53 cards" in e for e in errors_for(doc))


def test_undeclared_variable_reference():
    doc = base_ruleset()
    doc["end"]["when"] = "match.missing >= 1"
    assert any("undeclared variable 'match.missing'" in e for e in errors_for(doc))


def test_variable_scope_mismatch():
    doc = base_ruleset()
    doc["end"]["when"] = "deal.score >= 1"  # score is seatMatch
    assert any("scope 'seatMatch'" in e and "deal.score" in e for e in errors_for(doc))


def test_builtin_deal_index_allowed():
    doc = base_ruleset()
    doc["defs"] = {"parity() -> int": "deal.index % 2"}
    assert errors_for(doc) == []


def test_card_not_in_deck():
    doc = base_ruleset()
    doc["deck"] = {"base": "french-52", "remove": ["9C"]}
    doc["phases"][1]["params"]["firstLeader"] = "holderOf('9C')"
    assert any("card '9C' not in the deck" in e for e in errors_for(doc))


def test_card_in_deck_ok():
    doc = base_ruleset()
    doc["phases"][1]["params"]["firstLeader"] = "holderOf('2C')"
    assert errors_for(doc) == []


def test_euchre_deck_size():
    doc = base_ruleset()
    doc["deck"] = {"base": "euchre-24"}
    doc["phases"][0]["params"]["packets"] = [{"to": "hand", "each": 3}, {"to": "kitty", "count": 4}]
    doc["players"] = {"counts": [4], "default": 4, "teams": "none"}
    assert consistency.deck_size(doc["deck"]) == 24
    assert errors_for(doc) == []


def test_unknown_base_deck_is_skipped_not_failed():
    doc = base_ruleset()
    doc["deck"] = {"base": "tarot-78"}
    assert consistency.deck_size(doc["deck"]) is None
    assert errors_for(doc) == []


def test_deck_remove_applies_per_copy():
    # 80-card Double-Deck Pinochle: euchre-24 minus the four 9s, x4 copies.
    deck = {"base": "euchre-24", "copies": 4, "remove": ["9C", "9D", "9H", "9S"]}
    assert consistency.deck_size(deck) == 80
    assert "9C" not in consistency.deck_cards(deck)
    assert "AC" in consistency.deck_cards(deck)


def test_score_phase_without_award():
    doc = base_ruleset()
    doc["phases"][2]["params"] = {}
    assert any("no effects or award" in e for e in errors_for(doc))


def test_players_default_not_in_counts():
    doc = base_ruleset()
    doc["players"]["default"] = 5
    assert any("players.default 5 not in counts" in e for e in errors_for(doc))


def test_move_effect_zone_checked():
    doc = base_ruleset()
    doc["phases"][1]["params"]["onTrickEnd"] = [
        {"move": {"from": "trick", "to": "void", "cards": "all"}}
    ]
    assert any("unknown zone 'void'" in e for e in errors_for(doc))


def test_nested_effect_rule_checked():
    doc = base_ruleset()
    doc["phases"][2]["params"]["effects"] = [
        {"if": "true", "then": [{"add": "match.score[0]", "value": "1"}], "rule": "TST-7.7"}
    ]
    assert any("unknown rule 'TST-7.7'" in e for e in errors_for(doc))


# --- overlays ---------------------------------------------------------------


def test_overlay_bad_extends():
    errors = []
    consistency.check_overlay(
        {"format": "parlor.overlay/1", "kind": "variant", "extends": "nope"}, errors, {}
    )
    assert any("not '<id>@<version-constraint>'" in e for e in errors)


def test_overlay_version_mismatch():
    base = {"id": "test.game", "version": "1.0.0"}
    errors = []
    consistency.check_overlay(
        {"format": "parlor.overlay/1", "kind": "variant", "extends": "test.game@^2.0"},
        errors,
        {"test.game": base},
    )
    assert any("base version is 1.0.0" in e for e in errors)


def test_overlay_version_ok():
    base = {"id": "test.game", "version": "1.2.3"}
    errors = []
    consistency.check_overlay(
        {"format": "parlor.overlay/1", "kind": "variant", "extends": "test.game@^1.0"},
        errors,
        {"test.game": base},
    )
    assert errors == []


def test_overlay_bad_patch_op():
    errors = []
    consistency.check_overlay(
        {
            "format": "parlor.overlay/1",
            "kind": "variant",
            "extends": "test.game@^1.0",
            "patch": [{"op": "upsert", "path": "/x"}],
        },
        errors,
        {},
    )
    assert any("patch[0] op" in e for e in errors)


def test_overlay_house_option_not_in_base():
    base = {"id": "test.game", "version": "1.0.0", "options": [{"id": "target"}]}
    errors = []
    consistency.check_overlay(
        {
            "format": "parlor.overlay/1",
            "kind": "house",
            "extends": "test.game@^1.0",
            "options": {"nope": True},
        },
        errors,
        {"test.game": base},
    )
    assert any("not an option of test.game" in e for e in errors)


def test_overlay_missing_base_is_ok():
    errors = []
    consistency.check_overlay(
        {"format": "parlor.overlay/1", "kind": "variant", "extends": "other.game@^1.0"}, errors, {}
    )
    assert errors == []


# --- check_file / check.sh ---------------------------------------------------


def test_check_file_examples_pass():
    for f in sorted((ROOT / "examples").glob("*.json")):
        assert consistency.check_file(f) == [], f.name


def test_check_file_unknown_format(tmp_path):
    p = tmp_path / "x.json"
    p.write_text(json.dumps({"format": "parlor.bogus/9"}))
    assert any("unknown format" in e for e in consistency.check_file(p))


def test_check_file_bad_json(tmp_path):
    p = tmp_path / "x.json"
    p.write_text("{not json")
    assert any("cannot read JSON" in e for e in consistency.check_file(p))


def test_check_sh_passes():
    r = subprocess.run(["sh", str(ROOT / "scripts" / "check.sh")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "files OK" in r.stdout


def test_check_sh_fails_on_bad_file(tmp_path, monkeypatch):
    # check.sh reads from the repo root, so point it at a temp root with one bad file.
    (tmp_path / "examples").mkdir()
    (tmp_path / "scripts").mkdir()
    (tmp_path / "schema").mkdir()
    bad = base_ruleset()
    bad["phases"][0]["rule"] = "TST-9.9"
    (tmp_path / "examples" / "bad.json").write_text(json.dumps(bad))
    (tmp_path / "scripts" / "consistency.py").write_text(
        (ROOT / "scripts" / "consistency.py").read_text()
    )
    (tmp_path / "scripts" / "check.sh").write_text((ROOT / "scripts" / "check.sh").read_text())
    (tmp_path / "schema" / "ruleset.schema.json").write_text(
        (ROOT / "schema" / "ruleset.schema.json").read_text()
    )
    if (ROOT / ".venv").is_dir():
        (tmp_path / ".venv").symlink_to(ROOT / ".venv")
    r = subprocess.run(
        ["sh", str(tmp_path / "scripts" / "check.sh")], capture_output=True, text=True
    )
    assert r.returncode == 1
    assert "unknown rule 'TST-9.9'" in r.stdout
