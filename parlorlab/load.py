"""Ruleset loading: document validation, deck build, seating, option defaults."""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .state import GameState, Zones, deck_cards


class LoadError(Exception):
    """A ruleset document could not be loaded."""


def load_ruleset(path: str | Path) -> dict[str, Any]:
    """Read and structurally check a ruleset document (parlor.ruleset/1) or a
    multi-game session document (parlor.session/1)."""
    p = Path(path)
    try:
        doc = json.loads(p.read_text())
    except OSError as e:
        raise LoadError(f"cannot read {p}: {e}") from e
    except json.JSONDecodeError as e:
        raise LoadError(f"{p} is not valid JSON: {e}") from e
    if doc.get("format") == "parlor.session/1":
        return load_session(p, doc)
    if doc.get("format") != "parlor.ruleset/1":
        raise LoadError(f"{p}: expected format parlor.ruleset/1, got {doc.get('format')!r}")
    for key in (
        "id",
        "game",
        "version",
        "phases",
        "zones",
        "players",
        "deck",
        "orders",
        "options",
        "vars",
        "defs",
        "setup",
        "end",
    ):
        if key not in doc:
            raise LoadError(f"{p}: missing required key {key!r}")
    assert isinstance(doc, dict)
    return doc


def load_session(path: str | Path, doc: dict[str, Any]) -> dict[str, Any]:
    """Read and structurally check a multi-game session document
    (parlor.session/1): N child rulesets played back to back, whose combined
    result resolves the overall winner (proposal 0037 / decision 0054)."""
    p = Path(path)
    for key in ("id", "game", "version", "parts", "combine"):
        if key not in doc:
            raise LoadError(f"{p}: missing required key {key!r}")
    parts = doc.get("parts")
    if not isinstance(parts, list) or not parts:
        raise LoadError(f"{p}: parts must be a non-empty list")
    for i, part in enumerate(parts):
        if not isinstance(part, dict):
            raise LoadError(f"{p}: parts[{i}] is not an object")
        if part.get("format") != "parlor.ruleset/1":
            raise LoadError(
                f"{p}: parts[{i}] must be a parlor.ruleset/1 document, got {part.get('format')!r}"
            )
        for key in (
            "id",
            "game",
            "version",
            "phases",
            "zones",
            "players",
            "deck",
            "orders",
            "options",
            "vars",
            "defs",
            "setup",
            "end",
        ):
            if key not in part:
                raise LoadError(f"{p}: parts[{i}] missing required key {key!r}")
    combine = doc.get("combine")
    if not isinstance(combine, dict):
        raise LoadError(f"{p}: combine must be an object")
    if "rank" not in combine:
        raise LoadError(f"{p}: combine needs a rank expression")
    return doc


def load_overlay(path: str | Path) -> dict[str, Any]:
    """Read an overlay document (parlor.overlay/1)."""
    p = Path(path)
    try:
        doc = json.loads(p.read_text())
    except OSError as e:
        raise LoadError(f"cannot read {p}: {e}") from e
    except json.JSONDecodeError as e:
        raise LoadError(f"{p} is not valid JSON: {e}") from e
    if doc.get("format") != "parlor.overlay/1":
        raise LoadError(f"{p}: expected format parlor.overlay/1, got {doc.get('format')!r}")
    if "extends" not in doc or "patch" not in doc:
        raise LoadError(f"{p}: overlay needs extends and patch")
    assert isinstance(doc, dict)
    return doc


def _patch_index_path(doc: dict[str, Any], path: str) -> tuple[Any, ...]:
    """Split an overlay path into its components, joining byId/<<id>> pairs.

    Paths look like /phases/byId/play/params/tricks or /options/byId/target/default
    or /defs/<def-key>. Returns a chain of keys into the document; byId and its
    id are joined into a single "byId/<id>" step.
    """
    parts = [p for p in path.split("/") if p]
    joined: list[str] = []
    i = 0
    while i < len(parts):
        if parts[i] == "byId" and i + 1 < len(parts):
            joined.append(f"byId/{parts[i + 1]}")
            i += 2
        else:
            joined.append(parts[i])
            i += 1
    if not joined:
        raise LoadError(f"empty patch path {path!r}")
    return tuple(joined)


def _resolve_index(doc: Any, key: str) -> tuple[int, Any]:
    """Resolve one path step: a list index, or byId/<id> into a list of dicts."""
    if key.startswith("byId/"):
        wanted = key[len("byId/") :]
        if isinstance(doc, list):
            for i, item in enumerate(doc):
                if isinstance(item, dict) and item.get("id") == wanted:
                    return i, item
            raise LoadError(f"byId: no element with id {wanted!r}")
        if isinstance(doc, dict):
            if wanted in doc:
                return -1, doc[wanted]
            raise LoadError(f"byId: no key {wanted!r}")
        raise LoadError("byId into a non-container")
    if isinstance(doc, list):
        if not key.isdigit():
            raise LoadError(f"list path step {key!r} is not an index or byId/<id>")
        i = int(key)
        return i, doc[i]
    if isinstance(doc, dict):
        return -1, doc.get(key)
    raise LoadError("cannot descend into a scalar")


def apply_overlay(base: dict[str, Any], overlay: Mapping[str, Any]) -> dict[str, Any]:
    """Apply an overlay's options overrides and patch ops onto a deep copy of base."""
    import copy

    doc = copy.deepcopy(base)
    # Option overrides: overlay 'options' is a dict of option-id -> new default.
    for opt_id, value in (overlay.get("options") or {}).items():
        found = False
        for opt in doc.get("options", []):
            if opt.get("id") == opt_id:
                opt["default"] = value
                found = True
                break
        if not found:
            raise LoadError(f"overlay option {opt_id!r} is not an option of {base.get('id')!r}")
    for i, patch in enumerate(overlay.get("patch", [])):
        op = patch.get("op")
        path = patch.get("path", "")
        keys = _patch_index_path(doc, path)
        # Walk to the parent of the final key.
        parent: Any = doc
        for key in keys[:-1]:
            idx, parent = _resolve_index(parent, key)
        last = keys[-1]
        if op == "add":
            if isinstance(parent, dict):
                parent[last] = copy.deepcopy(patch.get("value"))
            elif isinstance(parent, list):
                parent.append(copy.deepcopy(patch.get("value")))
            else:
                raise LoadError(f"patch[{i}]: cannot add into {type(parent).__name__}")
        elif op == "replace":
            if isinstance(parent, dict):
                if last not in parent:
                    raise LoadError(f"patch[{i}]: replace target missing: {last!r}")
                parent[last] = copy.deepcopy(patch.get("value"))
            elif isinstance(parent, list):
                idx, _ = _resolve_index(parent, last)
                parent[idx] = copy.deepcopy(patch.get("value"))
            else:
                raise LoadError(f"patch[{i}]: cannot replace in {type(parent).__name__}")
        elif op == "append":
            if isinstance(parent, list):
                parent.append(copy.deepcopy(patch.get("value")))
            elif isinstance(parent, dict):
                existing = parent.get(last)
                if not isinstance(existing, list):
                    raise LoadError(f"patch[{i}]: append target {last!r} is not a list")
                existing.append(copy.deepcopy(patch.get("value")))
            else:
                raise LoadError(f"patch[{i}]: append needs a list")
        elif op == "remove":
            if isinstance(parent, dict):
                parent.pop(last, None)
            elif isinstance(parent, list):
                idx, _ = _resolve_index(parent, last)
                parent.pop(idx)
            else:
                raise LoadError(f"patch[{i}]: cannot remove from {type(parent).__name__}")
        else:
            raise LoadError(f"patch[{i}]: unknown op {op!r}")
    return doc


def default_options(doc: Mapping[str, Any]) -> dict[str, Any]:
    return {o["id"]: o.get("default") for o in doc.get("options", [])}


def new_state(
    doc: Mapping[str, Any],
    num_players: int | None = None,
    overrides: Mapping[str, Any] | None = None,
) -> GameState:
    """Build the initial GameState for a ruleset: deck not yet dealt."""
    players = doc["players"]
    n = num_players if num_players is not None else int(players["default"])
    counts = [int(c) for c in players.get("counts", [])]
    if counts and n not in counts:
        raise LoadError(f"{n} players is not supported; counts={counts}")
    teams_mode = players.get("teams", "none")
    if teams_mode == "partnershipOpposite":
        num_teams = 2
    elif teams_mode == "assigned":
        # Proposal 0005: card-based partnerships. The ruleset assigns seats to
        # teams at runtime by writing a seat-scoped var (team/partner/opponents
        # consult it); before any assignment seats read as their own team.
        num_teams = int(players.get("numTeams", 2))
    else:
        num_teams = n  # every seat is its own team
    zone_ids = tuple(z["id"] for z in doc["zones"])
    scopes = {z["id"]: z.get("scope", "shared") for z in doc["zones"]}
    options = default_options(doc)
    options.update(overrides or {})
    # vars[scope][name][key] = initial value
    vars_: dict[str, dict[str, dict[Any, Any]]] = {"match": {}, "team": {}, "deal": {}, "seat": {}}
    var_scope: dict[str, str] = {}
    var_type: dict[str, str] = {}
    for name, spec in doc.get("vars", {}).items():
        scope = spec.get("scope", "match")
        initial = _initial_value(spec.get("initial", "0"))
        if scope == "match":
            vars_["match"][name] = {0: initial}
            var_scope[name] = "match"
        elif scope == "teamMatch":
            vars_["team"][name] = {t: initial for t in range(num_teams)}
            var_scope[name] = "team"
        elif scope == "seatMatch":
            vars_["seat"][name] = {s: initial for s in range(n)}
            var_scope[name] = "seat"
        elif scope == "deal":
            vars_["deal"][name] = {0: initial}
            var_scope[name] = "deal"
        elif scope == "teamDeal":
            vars_["team"][name] = {t: initial for t in range(num_teams)}
            var_scope[name] = "team"
        elif scope == "seatDeal":
            vars_["seat"][name] = {s: initial for s in range(n)}
            var_scope[name] = "seat"
        else:
            raise LoadError(f"unknown var scope {scope!r}")
        var_type[name] = str(spec.get("type", "int"))
    state = GameState(
        ruleset_id=str(doc.get("id", "?")),
        num_seats=n,
        num_teams=num_teams,
        zones=Zones(ids=zone_ids, scopes=scopes),
        vars=vars_,
        var_type=var_type,
        rng_state=(),
        options=options,
        ruleset=doc,
        var_scope=var_scope,
    )
    return state


def _initial_value(raw: Any) -> Any:
    if isinstance(raw, (int, float, bool)):
        return raw
    text = str(raw)
    if text == "true":
        return True
    if text == "false":
        return False
    if text == "null" or text == "":
        return None
    try:
        return int(text)
    except ValueError:
        return text


def initial_deck(doc: Mapping[str, Any]) -> list[str]:
    return deck_cards(doc["deck"])
