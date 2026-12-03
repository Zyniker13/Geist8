"""Game-log file format: a JSON record of a played game that replays exactly.

A log file has:
- `ruleset`: the ruleset file the game was played with;
- `overlay`: optional overlay (variant/house) applied on top;
- `seed`: the seed the game was started with;
- `moves`: the move list as returned by `legal_moves`/`apply`.

`replay(path)` rebuilds the game from those and asserts the recorded moves
are exactly the legal ones at every step, so the same seed gives the same
game log (ROADMAP fixed choice).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .engine import apply, is_finished, legal_moves, new_game
from .load import apply_overlay, load_ruleset
from .state import GameState


def to_json(
    state: GameState,
    moves: list[dict[str, Any]],
    ruleset_path: str,
    seed: int,
    overlay_path: str | None = None,
) -> dict[str, Any]:
    """The on-disk log record for a finished (or in-progress) game."""
    return {
        "format": "parlorlab.game-log/1",
        "ruleset": ruleset_path,
        "overlay": overlay_path,
        "seed": seed,
        "moves": [dict(m) for m in moves],
    }


def write_log(path: str | Path, record: dict[str, Any]) -> None:
    Path(path).write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")


def read_log(path: str | Path) -> dict[str, Any]:
    record: dict[str, Any] = json.loads(Path(path).read_text())
    if record.get("format") != "parlorlab.game-log/1":
        raise ValueError(f"not a parlorlab game log: {path}")
    return record


def _start(record: dict[str, Any], doc: dict[str, Any]) -> GameState:
    state = new_game(doc, seed=int(record["seed"]))
    return state


def replay(record: dict[str, Any], ruleset_dir: str | Path = ".") -> GameState:
    """Replay a recorded game; every move must be the legal one at its step."""
    ruleset_path = Path(ruleset_dir) / record["ruleset"]
    doc: dict[str, Any] = load_ruleset(str(ruleset_path))
    overlay = record.get("overlay")
    if overlay:
        overlay_path = Path(ruleset_dir) / overlay
        overlay_doc: Any = json.loads(overlay_path.read_text())
        doc = apply_overlay(doc, overlay_doc)
    state = _start(record, doc)
    for move in record["moves"]:
        legal = legal_moves(state)
        if move not in legal:
            raise ValueError(f"replayed move not legal at step {len(state.log)}: {move!r}")
        state = apply(state, move)
    if not is_finished(state):
        raise ValueError("replayed log does not reach a finished game")
    return state
