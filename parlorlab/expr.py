"""The Parlor expression DSL.

A small, total evaluator for the expression language rulesets use inside strings:
literals, identifiers (options/vars/context), member access, indexing, calls,
unary/binary operators, the ternary, and list literals. Everything is evaluated
against an `EvalContext`; unknown names raise `ExprError` rather than guessing.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any


class ExprError(Exception):
    """An expression could not be parsed or evaluated."""


# ---------------------------------------------------------------- tokens


@dataclass(frozen=True)
class _Tok:
    kind: str  # ident num str op punct end
    text: str


def _tokenize(src: str) -> list[_Tok]:
    toks: list[_Tok] = []
    i, n = 0, len(src)
    ops2 = ("&&", "||", "==", "!=", ">=", "<=")
    while i < n:
        c = src[i]
        if c.isspace():
            i += 1
            continue
        if src[i : i + 2] in ops2:
            toks.append(_Tok("op", src[i : i + 2]))
            i += 2
            continue
        if c in "!<>+-*/%":
            toks.append(_Tok("op", c))
            i += 1
            continue
        if c in "()[],:.?":
            toks.append(_Tok("punct", c))
            i += 1
            continue
        if c == "'":
            j = src.find("'", i + 1)
            if j < 0:
                raise ExprError(f"unterminated string at {i}")
            toks.append(_Tok("str", src[i + 1 : j]))
            i = j + 1
            continue
        if c.isdigit():
            j = i
            while j < n and src[j].isdigit():
                j += 1
            toks.append(_Tok("num", src[i:j]))
            i = j
            continue
        if c.isalpha() or c == "_":
            j = i
            while j < n and (src[j].isalnum() or src[j] == "_"):
                j += 1
            toks.append(_Tok("ident", src[i:j]))
            i = j
            continue
        raise ExprError(f"unexpected character {c!r} at {i}")
    toks.append(_Tok("end", ""))
    return toks


# ---------------------------------------------------------------- AST

# Nodes are plain tuples: (kind, *children). `Node` is the type alias; the
# parser and evaluator are the only consumers.

Node = tuple[Any, ...]

# Parse trees are pure functions of the source text, so the cache is safe.
# Def bodies re-evaluate on every call (canStack runs per candidate move),
# and re-parsing each time dominated the solitaire move generation profile.
_PARSE_CACHE: dict[str, Node] = {}


def parse(src: str) -> Node:
    node = _PARSE_CACHE.get(src)
    if node is None:
        toks = _tokenize(src)
        parser = _Parser(toks)
        node = parser.parse_ternary()
        parser.expect("end")
        if len(_PARSE_CACHE) < 4096:
            _PARSE_CACHE[src] = node
    return node


class _Parser:
    def __init__(self, toks: list[_Tok]) -> None:
        self.toks = toks
        self.pos = 0

    def peek(self) -> _Tok:
        return self.toks[self.pos]

    def next(self) -> _Tok:
        tok = self.toks[self.pos]
        self.pos += 1
        return tok

    def expect(self, text: str) -> _Tok:
        tok = self.next()
        if tok.text != text and tok.kind not in (text,):
            raise ExprError(f"expected {text!r}, got {tok.text!r}")
        return tok

    def at_punct(self, text: str) -> bool:
        tok = self.peek()
        return tok.kind == "punct" and tok.text == text

    def at_op(self, text: str) -> bool:
        tok = self.peek()
        return tok.kind == "op" and tok.text == text

    def parse_ternary(self) -> Node:
        cond = self.parse_or()
        if self.at_punct("?"):
            self.next()
            a = self.parse_ternary()
            self.expect(":")
            b = self.parse_ternary()
            return ("ifelse", cond, a, b)
        return cond

    def parse_or(self) -> Node:
        node = self.parse_and()
        while self.at_op("||"):
            self.next()
            node = ("or", node, self.parse_and())
        return node

    def parse_and(self) -> Node:
        node = self.parse_cmp()
        while self.at_op("&&"):
            self.next()
            node = ("and", node, self.parse_cmp())
        return node

    def parse_cmp(self) -> Node:
        node = self.parse_add()
        while True:
            tok = self.peek()
            if tok.kind == "op" and tok.text in ("==", "!=", ">=", "<=", ">", "<"):
                self.next()
                node = ("cmp", tok.text, node, self.parse_add())
            elif tok.kind == "ident" and tok.text == "in":
                self.next()
                node = ("in", node, self.parse_add())
            else:
                return node

    def parse_add(self) -> Node:
        node = self.parse_mul()
        while True:
            tok = self.peek()
            if tok.kind == "op" and tok.text in ("+", "-"):
                self.next()
                node = ("arith", tok.text, node, self.parse_mul())
            else:
                return node

    def parse_mul(self) -> Node:
        node = self.parse_unary()
        while True:
            tok = self.peek()
            if tok.kind == "op" and tok.text in ("*", "/", "%"):
                self.next()
                node = ("arith", tok.text, node, self.parse_unary())
            else:
                return node

    def parse_unary(self) -> Node:
        if self.at_op("!"):
            self.next()
            return ("not", self.parse_unary())
        if self.at_op("-"):
            self.next()
            return ("neg", self.parse_unary())
        return self.parse_postfix()

    def parse_postfix(self) -> Node:
        node = self.parse_primary()
        while True:
            if self.at_punct("."):
                self.next()
                name = self.expect("ident").text
                node = ("member", node, name)
            elif self.at_punct("["):
                self.next()
                idx = self.parse_ternary()
                self.expect("]")
                node = ("index", node, idx)
            elif self.at_punct("("):
                self.next()
                args: list[Node] = []
                if not self.at_punct(")"):
                    args.append(self.parse_ternary())
                    while self.at_punct(","):
                        self.next()
                        args.append(self.parse_ternary())
                self.expect(")")
                node = ("call", node, args)
            else:
                return node

    def parse_primary(self) -> Node:
        tok = self.next()
        if tok.kind == "num":
            return ("lit", int(tok.text))
        if tok.kind == "str":
            return ("lit", tok.text)
        if tok.kind == "ident":
            if tok.text == "true":
                return ("lit", True)
            if tok.text == "false":
                return ("lit", False)
            if tok.text == "null":
                return ("lit", None)
            if tok.text == "in":
                raise ExprError("'in' is a binary operator here")
            return ("name", tok.text)
        if tok.kind == "punct" and tok.text == "(":
            node = self.parse_ternary()
            self.expect(")")
            return node
        if tok.kind == "punct" and tok.text == "[":
            items: list[Node] = []
            if not self.at_punct("]"):
                items.append(self.parse_ternary())
                while self.at_punct(","):
                    self.next()
                    items.append(self.parse_ternary())
            self.expect("]")
            return ("list", items)
        raise ExprError(f"unexpected token {tok.text!r}")


# ---------------------------------------------------------------- evaluation

# Values: None, bool, int, str, suit str, Card, Seat(str), list/tuple, dict.
# The interpreter passes values it owns; this module never mutates them.


@dataclass
class EvalContext:
    """Names visible to an expression.

    `lookup` resolves dotted names (options.x, match.score, seat) and bare
    names (dealer, seat, true). `functions` resolves call targets by name.
    Built lazily by the interpreter; the evaluator is otherwise stateless.

    `refresh` re-targets a context built for one state at a newer state
    (effects rewrite the state as they run; the next effect must read the
    rewritten values). It is set by `build_ctx` and left None by synthetic
    child contexts, which delegate their lookups to the parent and inherit
    the refresh through the shared lookup chain.
    """

    lookup: Callable[[str], Any]
    functions: dict[str, Callable[..., Any]] = field(default_factory=dict)
    refresh: Callable[[Any], None] | None = None


_UNSET = object()


def evaluate(node: Node, ctx: EvalContext) -> Any:
    kind = node[0]
    if kind == "lit":
        return node[1]
    if kind == "name":
        if node[1] in ctx.functions:
            return ctx.functions[node[1]]
        return ctx.lookup(node[1])
    if kind == "member":
        base = evaluate(node[1], ctx)
        return _member(base, node[2], ctx)
    if kind == "index":
        base = evaluate(node[1], ctx)
        idx = evaluate(node[2], ctx)
        if isinstance(base, (list, tuple)):
            i = _as_index(idx)
            if i >= len(base):
                raise ExprError(f"index {i} out of range (len {len(base)})")
            return base[i]
        if isinstance(base, dict):
            if isinstance(idx, list):
                # deal.x[opponents(t)] style: sum across the listed keys.
                # A table keyed by team whose index list is seats resolves
                # each seat to its team key first.
                total = 0
                for k in idx:
                    if k not in base and isinstance(k, int):
                        # Seat list against a team-keyed table: fold to team.
                        try:
                            teams = ctx.lookup("teams")
                            if teams:
                                k = k % len(teams())
                        except Exception:
                            pass
                    total += _as_int(base.get(k, 0))
                return total
            return base.get(idx)
        if hasattr(base, "__getitem__"):
            # _VarView-style indexed reads (seat.x[s]); missing keys read None
            return base[idx]
        raise ExprError(f"cannot index {type(base).__name__}")
    if kind == "call":
        callee = node[1]
        arg_nodes = node[2]
        # Method calls may carry unevaluated binder args (z.sum(c, expr)); let
        # _method decide what to evaluate.
        if callee[0] == "member":
            base = evaluate(callee[1], ctx)
            return _method(base, callee[2], arg_nodes, ctx)
        args = [evaluate(a, ctx) for a in arg_nodes]
        if callee[0] == "name":
            fn = ctx.functions.get(callee[1])
            if fn is None:
                raise ExprError(f"unknown function {callee[1]!r}")
            return fn(*args)
        raise ExprError("unsupported call target")
    if kind == "ifelse":
        return evaluate(node[2], ctx) if _truthy(evaluate(node[1], ctx)) else evaluate(node[3], ctx)
    if kind == "or":
        return evaluate(node[1], ctx) if _truthy(evaluate(node[1], ctx)) else evaluate(node[2], ctx)
    if kind == "and":
        return evaluate(node[2], ctx) if _truthy(evaluate(node[1], ctx)) else evaluate(node[1], ctx)
    if kind == "not":
        return not _truthy(evaluate(node[1], ctx))
    if kind == "neg":
        return -_as_int(evaluate(node[1], ctx))
    if kind == "cmp":
        return _compare(node[1], evaluate(node[2], ctx), evaluate(node[3], ctx))
    if kind == "arith":
        return _arith(node[1], evaluate(node[2], ctx), evaluate(node[3], ctx))
    if kind == "in":
        item = evaluate(node[1], ctx)
        container = evaluate(node[2], ctx)
        if isinstance(container, (list, tuple)):
            return any(_eq(item, x) for x in container)
        raise ExprError(f"'in' needs a list, got {type(container).__name__}")
    if kind == "list":
        return [evaluate(item, ctx) for item in node[1]]
    raise ExprError(f"unknown node kind {kind!r}")


def evaluate_source(src: str, ctx: EvalContext) -> Any:
    return evaluate(parse(src), ctx)


def _truthy(v: Any) -> bool:
    if isinstance(v, bool):
        return v
    if v is None:
        return False
    if isinstance(v, (int, float)):
        return v != 0
    if isinstance(v, (list, tuple, str)):
        return len(v) > 0
    raise ExprError(f"{type(v).__name__} is not a condition")


def _as_int(v: Any) -> int:
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, int):
        return v
    raise ExprError(f"expected int, got {type(v).__name__}")


def _as_index(v: Any) -> int:
    i = _as_int(v)
    if i < 0:
        raise ExprError("negative index")
    return i


def _compare(op: str, a: Any, b: Any) -> bool:
    if op == "==":
        return _eq(a, b)
    if op == "!=":
        return not _eq(a, b)
    if a is None or b is None or isinstance(a, bool) or isinstance(b, bool):
        raise ExprError(f"cannot order {a!r} and {b!r}")
    if op == "<":
        return bool(a < b)
    if op == "<=":
        return bool(a <= b)
    if op == ">":
        return bool(a > b)
    if op == ">=":
        return bool(a >= b)
    raise ExprError(f"unknown comparison {op!r}")


def _eq(a: Any, b: Any) -> bool:
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    return bool(a == b)


def _arith(op: str, a: Any, b: Any) -> Any:
    if op == "+":
        if isinstance(a, str) and isinstance(b, str):
            raise ExprError("string concatenation is not part of the DSL")
        return _as_int(a) + _as_int(b)
    if op == "-":
        return _as_int(a) - _as_int(b)
    if op == "*":
        return _as_int(a) * _as_int(b)
    if op == "/":
        if _as_int(b) == 0:
            raise ExprError("division by zero")
        return _as_int(a) // _as_int(b)
    if op == "%":
        if _as_int(b) == 0:
            raise ExprError("modulo by zero")
        return _as_int(a) % _as_int(b)
    raise ExprError(f"unknown operator {op!r}")


def _member(base: Any, name: str, ctx: EvalContext) -> Any:
    if isinstance(base, str):
        # Jokers (proposal 0001): id "JokerN", rank "Joker", no suit.
        if base.startswith("Joker"):
            if name == "rank":
                return "Joker"
            if name == "suit":
                return ""
            if name == "id":
                return base
        # Tarot extension (proposal 0015): ids TrumpN (rank "T<n>", no suit)
        # and Fool (rank "Fool", no suit). Their effective suit is the literal
        # "trump" (matching the trick engine's _suit_of), so a ruleset's
        # strength/isTrump defs can compare c.suit == 'trump'.
        if base == "Fool":
            if name == "rank":
                return "Fool"
            if name == "suit":
                return "trump"
            if name == "id":
                return base
        if base.startswith("Trump"):
            if name == "rank":
                return "T" + base[len("Trump") :]
            if name == "suit":
                return "trump"
            if name == "id":
                return base
        if name == "rank":
            # Two-char ranks: "10" (the ten) and "NB" (the Knight, tarock).
            return base[:2] if base[:2] in ("10", "NB") else base[0]
        if name == "suit":
            return base[-1]
        if name == "id":
            return base
        # A contract string "3NT" also exposes .strain (the suit/NT part).
        if name == "strain" and base and base[-1].isupper() and base[-1] in "HCDSNT":
            return base[1:] if base[0].isdigit() else base
        raise ExprError(f"unknown card member {name!r}")
    if isinstance(base, dict):
        if name in base:
            return base[name]
        raise ExprError(f"unknown member {name!r}")
    if isinstance(base, (list, tuple)) and name == "cards":
        # A meld object is represented as its list of cards; .cards unwraps it.
        return list(base)
    if isinstance(base, _VarView):
        return base.read(name)
    if hasattr(base, "read"):
        return base.read(name)
    raise ExprError(f"cannot read member {name!r} of {type(base).__name__}")


class _VarView:
    """Reads match.x / deal.x / seat.x / team.x against the state's var tables."""

    def __init__(self, state: Any, prefix: str) -> None:
        self._state = state
        self._prefix = prefix

    def read(self, name: str) -> Any:
        state = self._state
        if self._prefix == "trick":
            if name == "number":
                return state.trick_number
            raise ExprError(f"unknown trick member {name!r}")
        if self._prefix == "options":
            return state.options.get(name)
        # resolve via the var declaration's scope (prefix is display sugar)
        scope = state.var_scope.get(name, "match")
        table = state.vars[scope].get(name, {})
        # A scalar var (declared "int"/"bool"/etc.) lives under key 0; a
        # map var (score tables) keeps its per-team/seat keys.
        declared = state.var_type.get(name, "")
        if (
            declared
            and not declared.endswith("?")
            and "map" not in declared
            and isinstance(table, dict)
            and set(table) <= {0}
        ):
            return table.get(0)
        return table

    def __getitem__(self, key: Any) -> Any:
        """seat.dealPoints[s] / team.score[t] style indexed reads."""
        state = self._state
        if self._prefix in ("match", "deal"):
            scope = "match" if self._prefix == "match" else "deal"
            table = state.vars[scope].get(str(key), {})
            return table.get(0)
        scope = "seat" if self._prefix == "seat" else "team"
        table = state.vars[scope].get(str(key), {})
        return table.get(int(key))


def _method(base: Any, name: str, args: list[Node], ctx: EvalContext) -> Any:
    """List methods. Two shapes exist in the DSL:

    - implicit binder: `z.map(cardValue)` — the def receives each item.
    - explicit binder: `z.sum(c, cardValue(c))` — the first arg is the binder
      name; the second is an expression evaluated with that name bound.
    """
    # Namespaced helper objects (bridge.score(...), scopa.prime(...)) route
    # through their attribute: the arg nodes are evaluated as a plain call.
    # List-like views (trick) fold over their cards via as_items(); only a view
    # with a call_method that does NOT also fold (a pure set predicate) routes
    # here first, so trick.sum(c, ...) keeps folding instead of hitting the
    # set-predicate path.
    if (
        not isinstance(base, (list, tuple))
        and hasattr(base, "call_method")
        and not hasattr(base, "as_items")
    ):
        args_vals = [evaluate(a, ctx) for a in args]
        return base.call_method(name, args_vals)
    if isinstance(base, (list, tuple)):
        if len(args) >= 2 and args[0][0] == "name":
            binder, body = args[0][1], args[1]
            filt = args[2] if len(args) == 3 else None
            return _fold(base, name, binder, body, ctx, filt)
        if len(args) == 1:
            if isinstance(args[0], tuple):
                fn = evaluate(args[0], ctx)
            else:
                fn = args[0]
            if name == "map":
                return [fn(item) for item in base]
            if name == "filter":
                return [item for item in base if _truthy(fn(item))]
            if name == "exists":
                return any(_truthy(fn(item)) for item in base)
            if name == "sum":
                return sum(_as_int(fn(item)) for item in base)
            if name == "count":
                return sum(1 for item in base if _truthy(fn(item)))
            if name == "contains":
                return fn in base
            if name == "max":
                vals = [_as_int(fn(item)) for item in base]
                return max(vals) if vals else 0
            if name == "min":
                vals = [_as_int(fn(item)) for item in base]
                return min(vals) if vals else 0
        if not args:
            if name == "count":
                return len(base)
            if name == "size":
                return len(base)
            if name == "contains":
                return False
            if name == "sum":
                return sum(_as_int(item) for item in base)
    # List-like views (trick) also support folds over their cards.
    items: list[Any] | None = None
    if not isinstance(base, (list, tuple)):
        items = base.as_items() if hasattr(base, "as_items") else None
    if items is not None:
        if len(args) == 2 and args[0][0] == "name":
            binder, body = args[0][1], args[1]
            filt_i = args[2] if len(args) == 3 else None
            return _fold(items, name, binder, body, ctx, filt_i)
        if not args and name == "sum":
            return sum(_as_int(item) for item in items)
        # A view that also carries call_method (trick's set predicates
        # hasRun/hasFour) routes the non-fold methods there.
        if hasattr(base, "call_method"):
            args_vals = [evaluate(a, ctx) for a in args]
            return base.call_method(name, args_vals)
        raise ExprError(f"unknown view method {name!r} with {len(args)} args")
    raise ExprError(f"cannot call method {name!r} on {type(base).__name__}")


def _fold(
    base: Any, name: str, binder: str, body: Node, ctx: EvalContext, filt: Node | None = None
) -> Any:
    def bound(v: Any) -> EvalContext:
        item = v[1] if isinstance(v, tuple) and len(v) == 2 and isinstance(v[1], str) else v
        return EvalContext(
            lookup=lambda n: item if n == binder else ctx.lookup(n),
            functions=ctx.functions,
        )

    def keep(item: Any) -> bool:
        return filt is None or _truthy(evaluate(filt, bound(item)))

    items = [item for item in base if keep(item)]
    if name == "map":
        return [evaluate(body, bound(item)) for item in items]
    if name == "filter":
        return [item for item in items if _truthy(evaluate(body, bound(item)))]
    if name == "exists":
        return any(_truthy(evaluate(body, bound(item))) for item in items)
    if name == "count":
        return sum(1 for item in items if _truthy(evaluate(body, bound(item))))
    if name == "sum":
        return sum(_as_int(evaluate(body, bound(item))) for item in items)
    if name == "max":
        vals = [_as_int(evaluate(body, bound(item))) for item in items]
        return max(vals) if vals else 0
    if name == "min":
        vals = [_as_int(evaluate(body, bound(item))) for item in items]
        return min(vals) if vals else 0
    raise ExprError(f"unknown list method {name!r}")
