#!/usr/bin/env python3
"""Check proposed rulesets against a proposed schema.

Runs the snapshot checker's own validation (inputs/scripts/consistency.py)
against proposed rulesets, but:

- the JSON Schema comes from ``schema/proposed/`` instead of
  ``inputs/schema/ruleset.schema.json``;
- deck-size counting includes the proposed ``deck.jokers`` count, which the
  snapshot checker does not know about yet.

Nothing under ``inputs/`` is read as writable or edited; the snapshot
checker module is imported read-only and the delta is applied at runtime.

Usage: python scripts/check_proposed.py [ruleset.json ...]
       (no args = all files under proposed-rulesets/)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from parlorlab.paths import INPUTS  # noqa: E402

INPUTS_CHECKER = INPUTS / "scripts" / "consistency.py"


# Proposed schema: the latest record's file under schema/proposed/.
def _schema_path() -> Path:
    files = sorted((ROOT / "schema" / "proposed").glob("*.schema.json"))
    if not files:
        sys.exit("no schema/proposed/*.schema.json found")
    return files[-1]


def _deck_size_with_jokers(base_decks: dict) -> callable:  # type: ignore[valid-type]
    """Build the snapshot deck-size formula + one line: jokers count as cards."""

    def size(deck: dict) -> int | None:
        base = deck.get("base")
        if base not in base_decks:
            return None
        ranks, suits = base_decks[base]
        copies = int(deck.get("copies", 1))
        size_ = (len(ranks) * len(suits) - len(deck.get("remove", []))) * copies
        size_ += len(deck.get("add", []))
        size_ += int(deck.get("jokers", 0))
        size_ += int(deck.get("trumps", 0))
        size_ += 1 if deck.get("fool") else 0
        return size_

    return size


def _patch_snapshot_tarot(snap: ModuleType) -> None:  # type: ignore[valid-type]
    """Teach the read-only snapshot checker the tarot deck (proposal 0015).

    The snapshot's BASE_DECKS has no tarot base and its CARD_ID_RE allows only
    the 13 french-52 rank tokens, so a tarot ruleset (a 14-rank ordinary suit
    with the Cavalier token "V" and the pip "1", plus deck.trumps/deck.fool)
    would fail check_ruleset on an unknown base and on any literal card id.
    The snapshot under inputs/ is never edited; the tarot deck and its card-id
    pattern are added here, on the Geist8 side, the same way deck_size is
    patched above.
    """
    import re

    tarot_ranks = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "N", "Q", "K"]
    snap.BASE_DECKS = dict(snap.BASE_DECKS)  # type: ignore[attr-defined]
    snap.BASE_DECKS["tarot-56"] = (tarot_ranks, ["C", "D", "H", "S"])  # type: ignore[attr-defined]
    # Austrian Tarock 54 (decision 0015): 32 suit cards + 22 trumps. The ordinary
    # ranks are asymmetric by suit colour — black (C, S) rank K,Q,NB,J,10,9,8,7
    # and red (D, H) rank K,Q,NB,J,1,2,3,4 — so the base tuple lists the black
    # ranks; deck_size counts len(ranks)*len(suits) per base, which would be wrong
    # here (32 suit cards, not 8*4=32 — actually 8 ranks * 4 suits = 32, correct),
    # but the snapshot deck_size uses the base tuple, so register the black ranks
    # (8) x 4 suits = 32 suit cards. The 22 trumps come from deck.trumps.
    snap.BASE_DECKS["tarock-54"] = (
        ["K", "Q", "NB", "J", "10", "9", "8", "7"],
        ["C", "S", "D", "H"],
    )  # type: ignore[attr-defined]
    # The tarot card id is a tarot rank plus a suit letter; the tarot ranks add
    # "1" (the tarot ace) and "N" (the Cavalier, per the 2026-12-10 maintainer
    # decision) to the french-52 tokens, keeping "A" so existing rulesets that
    # reference aces still validate. "N" (the tarot Cavalier) and "NB" (the
    # tarock Knight) are added for the tarot bases.
    snap.CARD_ID_RE = re.compile(r"^((?:10|NB|N|[A123456789JQK]))([CDHS])$")  # type: ignore[attr-defined]


def _load_snapshot_checker() -> ModuleType:
    import importlib.util

    spec = importlib.util.spec_from_file_location("snapshot_consistency", INPUTS_CHECKER)
    assert spec is not None and spec.loader is not None  # structural
    snap = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(snap)
    return snap


def _check_session(doc, validator, snap, errors: list[str]) -> None:
    """Structurally check a parlor.session/1 document: each part is an ordinary
    ruleset (schema + snapshot checked), and the wrapper carries the combine."""
    for key in ("id", "game", "version", "parts", "combine"):
        if key not in doc:
            errors.append(f"session: missing required key {key!r}")
    parts = doc.get("parts")
    if not isinstance(parts, list) or not parts:
        errors.append("session: parts must be a non-empty list")
        return
    for i, part in enumerate(parts):
        if not isinstance(part, dict):
            errors.append(f"session: parts[{i}] is not an object")
            continue
        if part.get("format") != "parlor.ruleset/1":
            errors.append(f"session: parts[{i}] must be a parlor.ruleset/1 document")
            continue
        for err in sorted(validator.iter_errors(part), key=str):
            errors.append(
                f"session parts[{i}] schema: " + " / ".join(map(str, err.path)) + ": " + err.message
            )
        snap.check_ruleset(part, errors)
    combine = doc.get("combine")
    if not isinstance(combine, dict) or "rank" not in combine:
        errors.append("session: combine needs a rank expression")


def main(argv: list[str]) -> int:
    schema_path = _schema_path()
    snap = _load_snapshot_checker()
    # Patch the deck-size formula in the snapshot checker's module dict.
    snap.deck_size = _deck_size_with_jokers(snap.BASE_DECKS)  # type: ignore[attr-defined]
    # Teach the snapshot checker the tarot deck (proposal 0015).
    _patch_snapshot_tarot(snap)  # type: ignore[attr-defined]

    import jsonschema

    schema = json.loads(schema_path.read_text())
    validator = jsonschema.Draft202012Validator(schema)

    targets = argv[1:]
    if not targets:
        targets = sorted(str(p) for p in (ROOT / "proposed-rulesets").rglob("*.json"))

    failures = 0
    for path in targets:
        p = Path(path)
        errors: list[str] = []
        try:
            doc = json.loads(p.read_text())
        except (OSError, json.JSONDecodeError) as e:
            print(f"FAIL {p.relative_to(ROOT)}\n  - cannot read JSON: {e}")
            failures += 1
            continue
        fmt = doc.get("format")
        if fmt == "parlor.ruleset/1":
            for err in sorted(validator.iter_errors(doc), key=str):
                errors.append("schema: " + " / ".join(map(str, err.path)) + ": " + err.message)
            snap.check_ruleset(doc, errors)
        elif fmt == "parlor.overlay/1":
            snap.check_overlay(doc, errors, snap.local_base_index())
        elif fmt == "parlor.session/1":
            _check_session(doc, validator, snap, errors)
        else:
            errors.append(f"unknown format '{fmt}'")
        if errors:
            failures += 1
            print(f"FAIL {p.relative_to(ROOT)}")
            for e in errors:
                print(f"  - {e}")
        else:
            print(f"OK   {p.relative_to(ROOT)}")
    if failures:
        print(f"consistency: {failures} failed")
        return 1
    n = len(targets)
    print(f"consistency: {n} proposed file(s) OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
