"""Tests for the expression evaluator."""

import pytest

from parlorlab.expr import EvalContext, ExprError, evaluate_source, parse


def ctx(lookup=None, functions=None) -> EvalContext:
    return EvalContext(
        lookup=lookup or (lambda name: {"true": True}.get(name)), functions=functions or {}
    )


def ev(src: str, c: EvalContext | None = None) -> object:
    return evaluate_source(src, c or ctx())


def test_literals() -> None:
    assert ev("1") == 1
    assert ev("'H'") == "H"
    assert ev("true") is True
    assert ev("false") is False
    assert ev("null") is None


def test_arithmetic_and_ternary() -> None:
    assert ev("1 + 2 * 3") == 7
    assert ev("10 % 3") == 1
    assert ev("31 / 4") == 7
    assert ev("x == 'H' ? 1 : 0", ctx(lookup=lambda n: {"x": "H"}[n])) == 1
    assert (
        ev("deal.index % 2 == 0 ? 'a' : 'b'", ctx(lookup=lambda n: {"deal": {"index": 3}}.get(n)))
        == "b"
    )


def test_boolean_ops() -> None:
    assert ev("true && false") is False
    assert ev("true || false") is True
    assert ev("!false") is True
    assert ev("1 < 2 && 2 <= 2") is True
    assert ev("'A' in ['J', 'Q', 'K']") is False
    assert ev("'J' in ['J', 'Q', 'K']") is True


def test_card_members() -> None:
    assert ev("c.rank", ctx(lookup=lambda n: {"c": "10H"}.get(n))) == "10"
    assert ev("c.suit", ctx(lookup=lambda n: {"c": "10H"}.get(n))) == "H"
    assert ev("c.id", ctx(lookup=lambda n: {"c": "QS"}.get(n))) == "QS"


def test_list_methods() -> None:
    assert ev(
        "z.map(cardValue)",
        ctx(
            lookup=lambda n: {"z": ["2C", "QS"]}.get(n),
            functions={"cardValue": lambda c: 13 if c == "QS" else 2},
        ),
    ) == [2, 13]
    assert (
        ev(
            "z.sum(c, cardValue(c))",
            ctx(
                lookup=lambda n: {"z": ["2C", "QS"]}.get(n),
                functions={"cardValue": lambda c: 13 if c == "QS" else 2},
            ),
        )
        == 15
    )
    assert ev("seats().exists(s, s == 1)", ctx(functions={"seats": lambda: [0, 1, 2, 3]})) is True
    assert ev("seats().count(s, s > 1)", ctx(functions={"seats": lambda: [0, 1, 2, 3]})) == 2
    assert ev("z.filter(c, c != '2C')", ctx(lookup=lambda n: {"z": ["2C", "3C"]}.get(n))) == ["3C"]


def test_call_and_index() -> None:
    assert (
        ev(
            "rankIndex('natural', c.rank)",
            ctx(lookup=lambda n: {"c": "8C"}.get(n), functions={"rankIndex": lambda o, r: 7}),
        )
        == 7
    )
    assert (
        ev(
            "zone('taken', s)[0]",
            ctx(lookup=lambda n: {"s": 2}.get(n), functions={"zone": lambda z, s=None: ["AH"]}),
        )
        == "AH"
    )


def test_errors() -> None:
    with pytest.raises(ExprError):
        parse("1 +")
    with pytest.raises(ExprError):
        ev("unknownFn(1)")
    with pytest.raises(ExprError):
        ev("'a' + 'b'")  # no string concatenation in the DSL
    with pytest.raises(ExprError):
        ev("1 / 0")
