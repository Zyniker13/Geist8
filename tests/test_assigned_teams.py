"""Proposal 0005: card-based (assigned) partnerships.

The ruleset assigns seats to teams at runtime by writing a seat-scoped var
with ordinary effects; team()/partner()/opponents() consult it. Doppelkopf
is the reference shape: the two queens of clubs are partners against the
other two.
"""

from __future__ import annotations

from pathlib import Path

from parlorlab.context import build_ctx
from parlorlab.deal import apply_deal
from parlorlab.effects import run_effects
from parlorlab.load import new_state

ROOT = Path(__file__).resolve().parent.parent


def doko_doc() -> dict:
    """A minimal four-seat doppelkopf-shaped doc: 48-card deal, teams assigned."""
    return {
        "id": "test.doppelkopf",
        "game": "doppelkopf",
        "format": "parlor.ruleset/1",
        "kind": "base",
        "version": "1.0.0",
        "engine": ">=1.0",
        "name": {"default": "Doppelkopf (test)"},
        "summary": {"default": "Card-based partnership test doc."},
        "classification": {"pagat": "test", "objective": "points", "tags": []},
        "sources": [
            {"id": "src", "title": "Test", "url": "https://example.com", "role": "primary"}
        ],
        "players": {"counts": [4], "default": 4, "teams": "assigned"},
        "deck": {
            "base": "french-52",
            "copies": 2,
            "remove": ["2C", "2D", "2H", "2S"],  # 96 cards minus deuces = 48
        },
        "zones": [{"id": "hand", "scope": "seat", "visibility": "owner"}],
        "players_count_unused": True,
        "vars": {
            "team": {"scope": "seatMatch", "type": "int", "initial": "null"},
            "score": {"scope": "teamMatch", "type": "int", "initial": "0"},
        },
        "defs": {},
        "setup": {"firstDealer": "first", "dealerRotation": "left"},
        "phases": [
            {"id": "deal", "mechanic": "deal", "params": {"packets": [{"to": "hand", "each": 12}]}}
        ],
        "end": {"check": "afterDeal", "rank": "descending(match.score)", "ties": "shared"},
        "rules": [],
        "orders": {},
        "options": [],
    }


def _dealt_state(rng_seed: int = 15):
    """Seed 15 puts one queen of clubs in each of seats 0 and 3."""
    doc = doko_doc()
    st = new_state(doc)
    st = apply_deal(st, __import__("random").Random(rng_seed))
    return doc, st


def _assigned_state(rng_seed: int = 15):
    """A dealt state whose seat.team var reflects the QC holdings.

    Seed 15 puts one queen of clubs in each of seats 0 and 3. The context is
    rebuilt after the effects run — build_ctx captures the state object, and
    effects return a new immutable state (exactly how every engine read-site
    does it: build ctx from the current state, then evaluate).
    """
    doc, st = _dealt_state(rng_seed)
    st, ctx = build_ctx(st)
    effects = [
        {"forEach": "seat", "do": [{"set": "seat.team[s]", "to": "0"}]},
        {
            "forEach": "seat",
            "do": [{"if": "contains(hand(s), 'QC')", "then": [{"set": "seat.team[s]", "to": "1"}]}],
        },
    ]
    st = run_effects(st, effects, ctx)
    st, ctx = build_ctx(st)
    return st, ctx


def test_assigned_teams_from_queens_of_clubs() -> None:
    """The two QC holders are team 1, everyone else team 0 — via ordinary effects."""
    st, ctx = _assigned_state()
    teams = st.vars["seat"]["team"]
    qc_holders = {s for s in range(4) if "QC" in st.zones.cards_of("hand", s)}
    assert len(qc_holders) == 2, "two copies of QC in the 48-card deck must be dealt"
    assert {teams[s] for s in qc_holders} == {1}
    assert all(teams[s] == 0 for s in range(4) if s not in qc_holders)
    # The context functions consult the map.
    for s in range(4):
        expected = 1 if s in qc_holders else 0
        assert ctx.functions["team"](s) == expected
    for s in qc_holders:
        assert ctx.functions["team"](ctx.functions["partner"](s)) == 1
        assert all(ctx.functions["team"](o) == 0 for o in ctx.functions["opponents"](s))


def test_trick_scoring_routes_through_assigned_teams() -> None:
    """_team_of_seat (trick attribution) honors the assigned map."""
    from parlorlab.engine import new_game as _ng  # noqa: F401  (engine registers first)
    from parlorlab.trick import _team_of_seat

    st, _ctx = _assigned_state()
    qc_holders = {s for s in range(4) if "QC" in st.zones.cards_of("hand", s)}
    holder = qc_holders.pop()
    assert _team_of_seat(st, holder) == 1
    non_holder = next(s for s in range(4) if s not in qc_holders and s != holder)
    assert _team_of_seat(st, non_holder) == 0


def test_unassigned_rulesets_keep_static_teams() -> None:
    """teams: partnershipOpposite still maps seat i to (i+2) as partner."""
    doc = doko_doc()
    doc["players"]["teams"] = "partnershipOpposite"
    st = new_state(doc)
    _, ctx = build_ctx(st)
    assert ctx.functions["team"](3) == 1
    assert ctx.functions["partner"](0) == 2
    assert ctx.functions["opponents"](0) == [1, 3]


def test_teams_assigned_before_effects_default_to_per_seat() -> None:
    """Before any assignment writes the var (initial null), team() falls back
    to the static seat % num_teams mapping."""
    doc = doko_doc()
    st = new_state(doc)
    _, ctx = build_ctx(st)
    assert [ctx.functions["team"](s) for s in range(4)] == [0, 1, 0, 1]
