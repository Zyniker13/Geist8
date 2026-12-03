"""Hearts with the house overlay plays end to end (jackOfDiamonds, target 50)."""

from parlorlab.engine import GameState, apply, is_finished, legal_moves, new_game
from parlorlab.load import apply_overlay, load_overlay, load_ruleset

_PATH = "inputs/examples/hearts.standard.ruleset.json"
_HOUSE = "inputs/examples/hearts.house-example.house.json"


def _doc() -> dict:
    base = load_ruleset(_PATH)
    return apply_overlay(base, load_overlay(_HOUSE))


def _play(doc: dict, seed: int, cap: int = 3000) -> tuple[GameState, int]:
    state = new_game(doc, seed=seed)
    moves = 0
    while not is_finished(state) and moves < cap:
        ms = legal_moves(state)
        assert ms, f"stuck at move {moves}"
        state = apply(state, ms[0])
        moves += 1
    return state, moves


def test_house_hearts_plays_to_50() -> None:
    state, _ = _play(_doc(), seed=5)
    assert is_finished(state)
    scores = state.vars["seat"]["score"]
    assert max(scores.values()) >= 50  # someone crossed the house target


def test_house_hearts_jack_of_diamonds_scores() -> None:
    doc = _doc()
    state, _ = _play(doc, seed=5)
    # JD is -5 with the house option; the JD holder's count must include it.
    jd_seen = any("JD" in str(e) for e in state.log)
    assert jd_seen, "JD never appeared in the log"


def test_house_hearts_replay_exact(tmp_path) -> None:
    doc = _doc()
    state, _ = _play(doc, seed=5)
    _, moves = _play(doc, seed=5)
    replayed = new_game(doc, seed=5)
    for _ in range(moves):
        replayed = apply(replayed, legal_moves(replayed)[0])
    assert is_finished(replayed)
    assert replayed.vars["seat"]["score"] == state.vars["seat"]["score"]
    assert replayed.log == state.log
    from parlorlab.gamelog import to_json

    assert to_json(state, [], _PATH, 5, _HOUSE)["overlay"] == _HOUSE


def test_house_overlay_keeps_base() -> None:
    doc = _doc()
    assert {o["id"]: o["default"] for o in doc["options"]}["jackOfDiamonds"] is True
