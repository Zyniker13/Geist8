#!/usr/bin/env python3
"""Consistency checker for Parlor ruleset and overlay files.

Validates every file in examples/ and rulesets/ (when present):
  - ruleset documents (format parlor.ruleset/1) against schema/ruleset.schema.json,
  - structural consistency: unique ids, deck sizes vs dealt cards, phase
    reachability, scoring effects, and that every referenced card, zone,
    rule, option or variable exists.
  - overlay documents (format parlor.overlay/1): id, version, extends and
    patch shape; option overrides must name options of the base ruleset.

Exit code 0 when everything passes, 1 otherwise. One line per error.
"""

import json
import re
import sys
from pathlib import Path

try:
    from jsonschema import Draft202012Validator
except ImportError:  # pragma: no cover
    Draft202012Validator = None

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "schema" / "ruleset.schema.json"

# Built-in base decks: name -> (ranks, suits).
BASE_DECKS = {
    "french-52": (
        ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"],
        ["C", "D", "H", "S"],
    ),
    "euchre-24": (["9", "10", "J", "Q", "K", "A"], ["C", "D", "H", "S"]),
}

# A card id is a rank plus a suit. The rank is a single character (A, 2-9,
# J, Q, K) or the two-character "10".
CARD_ID_RE = re.compile(r"^((?:10|[A23456789JQK]))([CDHS])$")
ZONE_REF_RE = re.compile(r"zone\(\s*'([A-Za-z0-9_-]+)'")
OPTION_REF_RE = re.compile(r"\boptions\.([A-Za-z_][A-Za-z0-9_]*)")
VAR_REF_RE = re.compile(r"\b(match|deal|team|seat)\.([A-Za-z_][A-Za-z0-9_]*)")
RULE_REF_KEYS = {"rule", "firstLeaderRule", "doubleRule", "winnerRule", "pointsRule"}
# A variable is addressable through any prefix of its scope: match.score may
# name a match, teamMatch or seatMatch variable; deal.x may name a deal,
# teamDeal or seatDeal variable (as in the examples).
SCOPE_FOR_PREFIX = {
    "match": {"match", "teamMatch", "seatMatch"},
    "deal": {"deal", "teamDeal", "seatDeal"},
    "team": {"teamMatch", "teamDeal"},
    "seat": {"seatMatch", "seatDeal"},
}
# Built-in context variables that need no declaration (deal number, etc.).
BUILTIN_VARS = {"deal": {"index"}}
EXTENDS_RE = re.compile(r"^(?P<id>[a-z][a-z0-9-]*\.[a-z0-9][a-z0-9-]*)@(?P<ver>[^@]+)$")
OVERLAY_OPS = {"add", "replace", "append", "remove"}


def deck_size(deck):
    base = deck.get("base")
    if base not in BASE_DECKS:
        return None
    ranks, suits = BASE_DECKS[base]
    copies = int(deck.get("copies", 1))
    # `remove` names distinct cards; each removed card is gone from every copy.
    size = (len(ranks) * len(suits) - len(deck.get("remove", []))) * copies
    size += len(deck.get("add", []))
    return size


def deck_cards(deck):
    base = deck.get("base")
    if base not in BASE_DECKS:
        return None
    ranks, suits = BASE_DECKS[base]
    cards = {r + s for r in ranks for s in suits}
    for c in deck.get("remove", []):
        cards.discard(c)
    for c in deck.get("add", []):
        cards.add(c)
    return cards


def valid_card_id(cid, cards):
    if not CARD_ID_RE.match(cid):
        return False
    return cards is None or cid in cards


def iter_strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for v in x.values():
            yield from iter_strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from iter_strings(v)


def version_satisfies(version, constraint):
    """version and constraint are 'x.y.z' or 'x.y'; constraint may be bare or ^-prefixed."""
    c = constraint.lstrip("^")
    v = [int(p) for p in version.split(".")]
    cparts = [int(p) for p in c.split(".")]
    if len(cparts) == 2:
        cparts.append(0)
    if len(v) == 2:
        v.append(0)
    if constraint.startswith("^"):
        return v[0] == cparts[0] and v >= cparts
    return v >= cparts


def check_ruleset(doc, errors):
    zone_ids = [z["id"] for z in doc.get("zones", [])]
    zones = set(zone_ids)
    rules = {r["id"] for r in doc.get("rules", [])}
    options = {o["id"] for o in doc.get("options", [])}
    phases = doc.get("phases", [])
    phase_ids = [p["id"] for p in phases]
    vars_ = doc.get("vars", {})
    cards = deck_cards(doc.get("deck", {}))

    # Unique ids.
    rule_ids = [r["id"] for r in doc.get("rules", [])]
    option_ids = [o["id"] for o in doc.get("options", [])]
    for kind, ids in (
        ("zone", zone_ids),
        ("rule", rule_ids),
        ("option", option_ids),
        ("phase", phase_ids),
    ):
        seen = set()
        for i in ids:
            if i in seen:
                errors.append(f"duplicate {kind} id '{i}'")
            seen.add(i)
    if len(phase_ids) != len(set(phase_ids)):
        return  # phase graph checks below assume unique ids

    # Players.
    players = doc.get("players", {})
    counts = players.get("counts", [])
    if players.get("default") not in counts:
        errors.append(f"players.default {players.get('default')} not in counts {counts}")

    # Deck size vs dealt cards.
    size = deck_size(doc.get("deck", {}))
    for p in phases:
        if p.get("mechanic") != "deal":
            continue
        for n in counts:
            dealt = 0
            for packet in p.get("params", {}).get("packets", []):
                if "each" in packet:
                    dealt += int(packet["each"]) * n
                elif "count" in packet:
                    dealt += int(packet["count"])
            if size is not None and dealt > size:
                errors.append(
                    f"phase '{p['id']}' deals {dealt} cards for {n} players but the deck has {size}"
                )

    # Phase graph: default flow is list order; 'next' overrides it.
    by_id = {p["id"]: p for p in phases}
    for p in phases:
        nxt = p.get("next")
        if nxt is not None and nxt not in by_id:
            errors.append(f"phase '{p['id']}' next references unknown phase '{nxt}'")
    edges = set()
    for i, p in enumerate(phases):
        nxt = p.get("next")
        if nxt is not None:
            edges.add((p["id"], nxt))
        elif i + 1 < len(phases):
            edges.add((p["id"], phases[i + 1]["id"]))
    reachable = {phases[0]["id"]}
    frontier = [phases[0]["id"]]
    while frontier:
        cur = frontier.pop()
        for a, b in edges:
            if a == cur and b not in reachable:
                reachable.add(b)
                frontier.append(b)
    for pid in phase_ids:
        if pid not in reachable:
            errors.append(f"phase '{pid}' is unreachable")

    # Rule references (phase.rule, option.rules, effect.rule, *Rule params, end.rule).
    def check_rule_ref(value, where):
        if isinstance(value, str) and value not in rules:
            errors.append(f"{where} references unknown rule '{value}'")

    for p in phases:
        check_rule_ref(p.get("rule"), f"phase '{p['id']}'")
        params = p.get("params", {})
        for key, value in params.items():
            if key in RULE_REF_KEYS and isinstance(value, str):
                check_rule_ref(value, f"phase '{p['id']}' param '{key}'")
            if key == "rule" and isinstance(value, dict):
                check_rule_ref(value.get("ruleId"), f"phase '{p['id']}' param '{key}'")
    for o in doc.get("options", []):
        for r in o.get("rules", []):
            check_rule_ref(r, f"option '{o['id']}'")
    check_rule_ref(doc.get("end", {}).get("rule"), "end")

    # Option references in expressions.
    for s in iter_strings(doc):
        for m in OPTION_REF_RE.finditer(s):
            if m.group(1) not in options:
                errors.append(f"expression references unknown option 'options.{m.group(1)}'")

    # Zone references in expressions and move effects.
    for s in iter_strings(doc):
        for m in ZONE_REF_RE.finditer(s):
            if m.group(1) not in zones:
                errors.append(f"expression references unknown zone '{m.group(1)}'")

    def check_effects(effects, where):
        for e in effects or []:
            if not isinstance(e, dict):
                continue
            check_rule_ref(e.get("rule"), f"{where} effect")
            move = e.get("move")
            if isinstance(move, dict):
                for k in ("from", "to"):
                    v = move.get(k)
                    if isinstance(v, str) and v not in zones:
                        errors.append(f"{where} move {k} references unknown zone '{v}'")
            for k in ("then", "else", "do"):
                if isinstance(e.get(k), list):
                    check_effects(e[k], where)

    for p in phases:
        for k in ("before", "after"):
            if isinstance(p.get(k), list):
                check_effects(p[k], f"phase '{p['id']}' {k}")
        params = p.get("params", {})
        if isinstance(params.get("effects"), list):
            check_effects(params["effects"], f"phase '{p['id']}' effects")
        for k in ("onCardPlayed", "onTrickEnd", "then"):
            if isinstance(params.get(k), list):
                check_effects(params[k], f"phase '{p['id']}' {k}")
    check_effects(doc.get("end", {}).get("matchEffects"), "end")

    # Variable references in expressions.
    for s in iter_strings(doc):
        for m in VAR_REF_RE.finditer(s):
            prefix, name = m.group(1), m.group(2)
            if name in BUILTIN_VARS.get(prefix, ()):
                continue
            if name not in vars_:
                errors.append(f"expression references undeclared variable '{prefix}.{name}'")
            elif vars_[name].get("scope") not in SCOPE_FOR_PREFIX[prefix]:
                errors.append(
                    f"variable '{name}' has scope '{vars_[name].get('scope')}', not usable as '{prefix}.{name}'"
                )

    # Card ids in expressions (the deck's own add/remove lists are excluded:
    # they name cards by id and are validated separately below).
    card_scan = {k: v for k, v in doc.items() if k != "deck"}
    for s in iter_strings(card_scan):
        for m in re.finditer(r"'((?:10|[A23456789JQK])[CDHS])'", s):
            if not valid_card_id(m.group(1), cards):
                errors.append(f"expression references card '{m.group(1)}' not in the deck")
    for c in doc.get("deck", {}).get("add", []):
        if not CARD_ID_RE.match(c):
            errors.append(f"deck.add entry '{c}' is not a card id")
    for c in doc.get("deck", {}).get("remove", []):
        if not CARD_ID_RE.match(c):
            errors.append(f"deck.remove entry '{c}' is not a card id")

    # Scoring: a score phase must award something.
    for p in phases:
        if p.get("mechanic") == "score":
            params = p.get("params", {})
            if "effects" not in params and "award" not in params:
                errors.append(f"score phase '{p['id']}' has no effects or award")


def check_overlay(doc, errors, local_bases):
    if doc.get("kind") not in ("variant", "house"):
        errors.append(f"overlay kind '{doc.get('kind')}' must be 'variant' or 'house'")
    ext = doc.get("extends", "")
    m = EXTENDS_RE.match(ext)
    if not m:
        errors.append(f"extends '{ext}' is not '<id>@<version-constraint>'")
        return
    base_id, constraint = m.group("id"), m.group("ver")
    for i, patch in enumerate(doc.get("patch", [])):
        if not isinstance(patch, dict) or patch.get("op") not in OVERLAY_OPS:
            errors.append(f"patch[{i}] op must be one of {sorted(OVERLAY_OPS)}")
            continue
        if not isinstance(patch.get("path"), str) or not patch["path"].startswith("/"):
            errors.append(f"patch[{i}] path must start with '/'")
    base = local_bases.get(base_id)
    if base is None:
        return  # base not in this repository; nothing more to check
    if not version_satisfies(base["version"], constraint):
        errors.append(f"extends '{ext}' but base version is {base['version']}")
    if doc.get("kind") == "house":
        base_options = {o["id"] for o in base.get("options", [])}
        for key in doc.get("options", {}):
            if key not in base_options:
                errors.append(f"house option '{key}' is not an option of {base_id}")


def check_file(path):
    errors = []
    try:
        doc = json.loads(Path(path).read_text())
    except (OSError, json.JSONDecodeError) as e:
        return [f"cannot read JSON: {e}"]
    fmt = doc.get("format")
    if fmt == "parlor.ruleset/1":
        if Draft202012Validator is not None:
            schema = json.loads(SCHEMA_PATH.read_text())
            for err in sorted(Draft202012Validator(schema).iter_errors(doc), key=str):
                errors.append("schema: " + " / ".join(map(str, err.path)) + ": " + err.message)
        check_ruleset(doc, errors)
    elif fmt == "parlor.overlay/1":
        check_overlay(doc, errors, local_base_index())
    else:
        errors.append(f"unknown format '{fmt}'")
    return errors


def local_base_index():
    index = {}
    for d in ("examples", "rulesets"):
        for f in (ROOT / d).glob("*.json"):
            try:
                doc = json.loads(f.read_text())
            except (OSError, json.JSONDecodeError):
                continue
            if doc.get("format") == "parlor.ruleset/1" and "id" in doc and "version" in doc:
                index[doc["id"]] = doc
    return index


def main(argv):
    files = []
    for d in ("examples", "rulesets"):
        files.extend(sorted((ROOT / d).glob("*.json")))
    if not files:
        print("consistency: no files found in examples/ or rulesets/", file=sys.stderr)
        return 1
    failed = False
    for f in files:
        for err in check_file(f):
            failed = True
            print(f"{f.relative_to(ROOT)}: {err}")
    if failed:
        return 1
    print(f"consistency: {len(files)} files OK")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
