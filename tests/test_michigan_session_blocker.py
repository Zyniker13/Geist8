"""Michigan (0037): the three-part session wrapper is the blocker.

Decision 0054 scoped the session wrapper as a top-level engine change (a
loader branch + a session-level game loop + a schema delta). This test is
the ROADMAP's "real attempt (code and tests that show exactly which rule
fails)" artifact: it shows concretely that a multi-game session cannot be
expressed as a single ruleset, because the DSL has no `session` primitive —
a ruleset document describes ONE game (one setup, one phase sequence, one
end), and there is no combinator for the overall result of N distinct games.
"""

import pytest

from parlorlab.load import LoadError, load_ruleset


def _single_ruleset() -> dict:
    """A minimal one-game ruleset (the shape the DSL accepts)."""
    return {
        "format": "parlor.ruleset/1",
        "id": "michigan-one-part",
        "game": "michigan",
        "kind": "base",
        "version": "1.0.0",
        "engine": ">=1.0",
        "name": {"key": "g", "default": "Michigan One Part"},
        "summary": {"key": "s", "default": "test"},
        "classification": {"pagat": "test", "objective": "test", "tags": ["test"]},
        "sources": [{"id": "t", "title": "t", "url": "https://example.com", "role": "primary"}],
        "players": {"counts": [4], "default": 4, "teams": "none"},
        "deck": {"base": "french-52"},
        "orders": {"natural": ["2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A"]},
        "options": [],
        "rules": [],
        "zones": [
            {"id": "layout", "scope": "seat", "visibility": "owner"},
            {"id": "stock", "scope": "shared", "visibility": "public", "faceDown": True},
        ],
        "vars": {},
        "defs": {},
        "setup": {"dealerRotation": "left", "firstDealer": "random"},
        "phases": [
            {
                "id": "deal",
                "mechanic": "deal",
                "rule": "T",
                "params": {"packets": [{"to": "layout", "each": 5}]},
            },
        ],
        "end": {"check": "afterDeal", "when": "false", "rank": "none", "ties": "impossible"},
        "display": {"layout": "around-table"},
        "ai": {"profile": "random", "params": {}},
    }


def test_a_single_ruleset_describes_one_game_not_a_session(tmp_path):
    """A ruleset document has one setup / one phases / one end — there is no
    `parts` or `session` key, so three distinct games cannot be composed."""
    doc = _single_ruleset()
    assert "parts" not in doc
    assert "session" not in doc
    # The three parts of Michigan are distinct games; a single ruleset can
    # hold at most one of them.
    p = tmp_path / "one.json"
    p.write_text(__import__("json").dumps(doc))
    loaded = load_ruleset(p)
    assert loaded["id"] == "michigan-one-part"


def test_a_session_document_is_rejected_by_the_loader(tmp_path):
    """A `parlor.session/1` document (the wrapper proposal 0037 describes) is
    not a format the loader accepts: the blocker is that no session primitive
    exists, so the wrapper cannot be built without the engine change 0054
    scoped."""
    session_doc = {
        "format": "parlor.session/1",
        "id": "michigan-three-part",
        "game": "michigan",
        "version": "1.0.0",
        "parts": [_single_ruleset(), _single_ruleset(), _single_ruleset()],
        "combine": {"rank": "descending(match.score)", "ties": "impossible"},
    }
    p = tmp_path / "session.json"
    p.write_text(__import__("json").dumps(session_doc))
    with pytest.raises(LoadError):
        load_ruleset(p)


def test_no_mechanic_composes_multiple_games():
    """The engine's mechanics are all single-game: none runs N games in
    sequence and combines their results. This is the concrete gap."""
    from parlorlab import engine

    engine._register_mechanics()
    mechanics = set(engine._APPLIERS) | set(engine._HANDLERS)
    # No session / multi-game mechanic exists.
    assert not any("session" in m for m in mechanics), mechanics
    assert "pile.adding" in mechanics  # sanity: single-game mechanics DO exist
    assert "draw.turn" in mechanics
