# Plan

- 2026-12-02: M1 architecture. The state is a frozen dataclass tree (`GameState` with
  zones, vars, rng); `legal_moves(state)` and `apply(state, move)` are pure functions
  returning new states; the game log is a JSON list of entries appended per applied move.
  One module per mechanic family under `parlorlab/mechanics/`, driven by a shared
  expression evaluator (`expr.py`) implementing the DSL from `docs/DSL-SURVEY.md`.
  Alternatives: a dict-based state (rejected: weaker typing, no frozen guarantees);
  interpreting mechanics with a generic effect VM only (rejected: per-mechanic params
  like trick winners and draws need bespoke logic anyway).
