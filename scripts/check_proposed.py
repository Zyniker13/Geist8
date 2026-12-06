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

ROOT = Path(__file__).resolve().parent.parent
INPUTS_CHECKER = ROOT / "inputs" / "scripts" / "consistency.py"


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


def _load_snapshot_checker() -> ModuleType:
    import importlib.util

    spec = importlib.util.spec_from_file_location("snapshot_consistency", INPUTS_CHECKER)
    assert spec is not None and spec.loader is not None  # structural
    snap = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(snap)
    return snap


def main(argv: list[str]) -> int:
    schema_path = _schema_path()
    snap = _load_snapshot_checker()
    # Patch the deck-size formula in the snapshot checker's module dict.
    snap.deck_size = _deck_size_with_jokers(snap.BASE_DECKS)  # type: ignore[attr-defined]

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
