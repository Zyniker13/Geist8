"""fishing.capture complement mode (decision 0050: Escoba's capture-to-15)."""

import parlorlab.engine  # noqa: F401  (registers mechanics)
from parlorlab import capture
from parlorlab.state import GameState, Zone, Zones


def _state(match, target=15):
    """A capture state with a table and a hand, and the given capture match."""
    st = GameState(
        ruleset_id="t",
        num_seats=2,
        num_teams=2,
        zones=Zones(
            ids=("table", "hand", "stock"),
            scopes={"table": "shared", "hand": "seat", "stock": "shared"},
            entries={
                ("table", None): Zone(cards=("7C", "8D"), faces=(True, True)),
                ("hand", 0): Zone(cards=("7C",), faces=(True,)),
            },
        ),
        vars={},
        rng_state=(),
        mech={"cap_phase": {"capture": {"match": match, "target": target, "value": "cv"}}},
    )
    # The capture value def: face value (7C=7, 8D=8).
    st = capture.replace(st, ruleset={"defs": {"cv() -> int": "c.rank == '7' ? 7 : 8"}})
    return st


def test_complement_target_is_fixed_minus_value(monkeypatch):
    """Escoba: a played card of value v captures the set summing to 15 - v."""
    monkeypatch.setattr(capture, "_params", lambda s: s.mech["cap_phase"])
    st = _state("complement", 15)
    assert capture._capture_target(st, 7) == 8
    assert capture._capture_target(st, 8) == 7
    assert capture._capture_target(st, 10) == 5


def test_default_capture_matches_the_played_card_value(monkeypatch):
    """Scopa (no match mode): the target is the played card's own value."""
    monkeypatch.setattr(capture, "_params", lambda s: s.mech["cap_phase"])
    st = _state("")
    assert capture._capture_target(st, 7) == 7
    assert capture._capture_target(st, 10) == 10


def test_complement_target_for_a_low_card(monkeypatch):
    """The complement target for a low card is high (15 - 1 = 14)."""
    monkeypatch.setattr(capture, "_params", lambda s: s.mech["cap_phase"])
    st = _state("complement", 15)
    assert capture._capture_target(st, 1) == 14
    assert capture._capture_target(st, 5) == 10
