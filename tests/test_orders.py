"""rankIndex is the DSL's canonical 'natural' ladder — ruleset orders are display.

Survey of the catalogue (2026-12-04): `orders.natural` lists come in three
shapes that cannot share one positional reading —

- ascending ladders (war/hearts/bridge 2..A, belote/skat 7..A, spades, euchre):
  low-to-high positional works;
- strict descending ladders (briscola A,3,K,..,2; pitch A..2; durak; sevens;
  scopa; pinochle-double-deck): only a high-first reading works;
- display ladders that are NOT rankings at all (whist/oh-hell A,2,..,K with a
  genuinely A-high game; klondike/spider/rummy foundations with A low;
  president 2,A,..,3; manille 7..A,10): no positional reading matches game
  truth (whist's list would rank the two above the king).

Because one catalogue field cannot mean three things, the engine treats
`rankIndex('natural', r)` as the fixed canonical ladder (A low, Joker above
the top) — the order klondike foundations, rummy sequences and spider
building already rely on. A ruleset whose trick strength differs from
natural must express it in its own def, exactly as catalogue decision
0019-ecarte does ("ace low, via a strength(c) def with a custom rank list").

The eight catalogue strength defs that assume A-high from the bare ladder
(belote, briscola, oh-hell, pitch, skat, spades, whist, euchre) are recorded
as a catalogue finding; `inputs/` is read-only here and is never edited.

These tests pin the contract so a future "helpful" rewrite cannot reintroduce
the positional mis-orderings this survey ruled out.
"""

from __future__ import annotations

from pathlib import Path

from parlorlab.context import build_ctx, rank_index_for
from parlorlab.expr import evaluate_source
from parlorlab.load import load_ruleset

INPUTS = Path(__file__).resolve().parents[1] / "inputs"


def _rank_index_of(doc: dict, rank: str) -> int:
    import parlorlab.engine  # noqa: F401  (registers mechanics; avoids the import cycle)
    from parlorlab.trick import _load_defs

    state = _new_state(doc)
    _state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    return int(evaluate_source(f"rankIndex('natural', '{rank}')", ctx))


def _new_state(doc: dict):
    from parlorlab.engine import new_game

    return new_game(doc, seed=1)


def _catalogue(name: str) -> dict:
    path = INPUTS / "rulesets" / f"{name}.standard.ruleset.json"
    if not path.exists():
        path = INPUTS / "examples" / f"{name}.standard.ruleset.json"
    return load_ruleset(path)


def test_briscola_ace_rank_matches_the_ladder_not_the_display_list() -> None:
    # The declared display list puts A first; rankIndex must NOT follow it
    # (that reading would break whist, whose list is provably not a ranking).
    doc = _catalogue("briscola")
    a, two = _rank_index_of(doc, "A"), _rank_index_of(doc, "2")
    assert a < two, f"briscola rankIndex A ({a}) must sit below 2 ({two})"


def test_whist_two_must_not_outrank_the_king() -> None:
    # The decisive counterexample: whist's A,2,..,K list read positionally
    # ranks 2 above K — absurd. The ladder keeps 2 < K.
    doc = _catalogue("whist")
    two, k = _rank_index_of(doc, "2"), _rank_index_of(doc, "K")
    assert two < k, f"whist 2 ({two}) must rank below K ({k})"


def test_klondike_foundation_chain_unchanged() -> None:
    """Solitaire builds A,2,...,K: rank_index must stay +1 per step there."""
    doc = _catalogue("klondike")
    for lo, hi in (("A", "2"), ("2", "3"), ("Q", "K")):
        assert _rank_index_of(doc, hi) == _rank_index_of(doc, lo) + 1


def test_joker_still_above_every_declared_rank() -> None:
    doc = _catalogue("briscola")
    top = max(_rank_index_of(doc, r) for r in doc["orders"]["natural"])
    assert _rank_index_of(doc, "Joker") > top


def test_rank_index_for_falls_back_to_the_ladder() -> None:
    # rank_index_for exists for future rulesets that DECLARE a real ranking
    # (list order = low to high); a ruleset with no such declaration gets the
    # canonical ladder. Build a minimal doc with no orders key.
    doc = _catalogue("briscola")
    stripped = {k: v for k, v in doc.items() if k != "orders"}
    state = _new_state(stripped)
    assert rank_index_for(state.ruleset, "natural", "A") == 0
    assert rank_index_for(state.ruleset, "natural", "K") == 12


def test_president_climbing_deuce_beats_the_ace() -> None:
    """climbing._rank_higher must read the ruleset's declared order.

    President's orders.natural (2,A,K,...,3) states its real ranking with
    the strongest rank first — the only climbing ruleset in the catalogue,
    so first=strongest is unambiguous here. The deck-ladder path put the
    deuce at the bottom and made every president capture comparison wrong.
    """
    import parlorlab.engine  # noqa: F401
    from parlorlab.climbing import _rank_higher

    doc = _catalogue("president")
    state = _new_state(doc)
    assert _rank_higher(state, "2", "A"), "president 2 must beat A"
    assert _rank_higher(state, "A", "K"), "president A must beat K"
    assert _rank_higher(state, "K", "4"), "president K must beat 4"
    assert _rank_higher(state, "5", "3"), "president 5 must beat 3"
    assert not _rank_higher(state, "3", "5"), "president 3 must not beat 5"


def test_climbing_undeclared_keeps_the_president_fallback() -> None:
    import parlorlab.engine  # noqa: F401
    from parlorlab.climbing import _rank_higher

    doc = _catalogue("president")
    stripped = {k: v for k, v in doc.items() if k != "orders"}
    state = _new_state(stripped)
    assert _rank_higher(state, "2", "A"), "fallback ladder: 2 beats A"
    assert _rank_higher(state, "A", "3"), "fallback ladder: A beats 3"
