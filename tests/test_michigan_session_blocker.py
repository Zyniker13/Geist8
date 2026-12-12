"""Michigan (0037): the three-part session wrapper.

The ROADMAP (M21) says to build the session wrapper that this test used to
describe and turn the blocker test into a passing test. The wrapper is now
built (`parlorlab/session.py`, `parlorlab/load.py`'s `parlor.session/1`
branch, and the engine's `new_game`/`legal_moves`/`apply` dispatch): a
session document composes N child rulesets played back to back, each run to
its own end, and the combine expression resolves the overall winner.

This test now asserts the wrapper WORKS: a session document loads, the
engine runs its parts in sequence, banks each part's seat scores, and
resolves the winner from the combined result.
"""

import json

from parlorlab.engine import apply, is_finished, legal_moves, new_game
from parlorlab.load import load_ruleset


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


def test_a_session_document_loads(tmp_path):
    """A `parlor.session/1` document is now a format the loader accepts (the
    blocker test asserted it was rejected — that was the gap M21 closed)."""
    session_doc = {
        "format": "parlor.session/1",
        "id": "michigan-three-part",
        "game": "michigan",
        "version": "1.0.0",
        "parts": [_single_ruleset(), _single_ruleset(), _single_ruleset()],
        "combine": {"rank": "descending(total)", "ties": "impossible"},
    }
    p = tmp_path / "session.json"
    p.write_text(json.dumps(session_doc))
    loaded = load_ruleset(p)
    assert loaded["format"] == "parlor.session/1"
    assert len(loaded["parts"]) == 3


def test_a_session_runs_its_parts_in_sequence(tmp_path):
    """The engine runs each part to its own end, banks the scores, and
    resolves the overall winner from the combined result."""
    import random
    from pathlib import Path

    scopa = (
        Path(__file__).resolve().parents[1] / "inputs" / "rulesets" / "scopa.standard.ruleset.json"
    )
    part = json.loads(scopa.read_text())
    session = {
        "format": "parlor.session/1",
        "id": "two-part-session",
        "game": "session-test",
        "version": "1.0.0",
        "parts": [part, part],
        "combine": {"rank": "descending(total)", "ties": "impossible"},
    }
    st = new_game(session, seed=1)
    assert st.mech.get("session") is True
    assert st.mech.get("session_index") == 0
    rng = random.Random(1)
    guard = 0
    while not is_finished(st) and guard < 4000:
        ms = legal_moves(st)
        if not ms:
            break
        st = apply(st, rng.choice(ms), rng)
        guard += 1
    assert is_finished(st)
    # The session banked both parts' scores and resolved a winner.
    total = st.mech.get("session_total") or {}
    assert total, "the session banked no scores"
    ranking = st.mech.get("session_ranking") or []
    assert ranking, "the session resolved no winner"
    # The top of the ranking holds the highest accumulated score.
    top = ranking[0]
    assert total.get(top) == max(total.values())


def test_a_single_ruleset_describes_one_game_not_a_session():
    """A ruleset document still has one setup / one phases / one end — the
    session is a SEPARATE top-level format, not a ruleset key."""
    doc = _single_ruleset()
    assert "parts" not in doc
    assert "session" not in doc
    assert doc["format"] == "parlor.ruleset/1"
