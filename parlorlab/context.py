"""Expression context: resolves names and builtin functions against GameState."""

from __future__ import annotations

import random
from dataclasses import replace
from typing import Any

from .expr import EvalContext, ExprError, _VarView
from .state import Card, GameState, Seat, Team, deck_cards


def _rank(card: Card) -> str:
    # Jokers (proposal 0001): id "JokerN", rank the literal "Joker", no suit.
    if card.startswith("Joker"):
        return "Joker"
    if card == "Fool":
        return "Fool"
    if card.startswith("Trump"):
        return "T" + card[len("Trump") :]
    # Two-char ranks: "10" (the ten) and "NB" (the Knight, tarock).
    return card[:2] if card[:2] in ("10", "NB") else card[0]


_RANK_ORDER = {"A": 14, "K": 13, "Q": 12, "J": 11, "10": 10}


def rank_index(order: str, rank: str) -> int:
    ranks = ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"]
    suits = ["C", "D", "H", "S"]
    if order != "natural":
        raise ValueError(f"unknown order {order!r}")
    # Jokers sit above the aces so a strength def can order several of them
    # by id (Bid Whist's big joker above the little one).
    if rank == "Joker":
        return len(ranks) + 1
    if rank == "Fool":
        return 0
    if rank.startswith("T") and rank[1:].isdigit():
        return len(ranks) + 2 + int(rank[1:])
    try:
        # Suit letters follow the same low-to-high convention the catalogue
        # uses for jack ordering (C < D < H < S).
        return suits.index(rank) if rank in suits else ranks.index(rank)
    except ValueError as e:
        raise ValueError(f"unknown rank {rank!r}") from e


def rank_index_for(ruleset: Any, order: str, rank: str) -> int:
    """`rankIndex(order, rank)` reading a ruleset's own declared ranking.

    The catalogue's `orders.natural` field is a display ladder, not a
    reliable ranking statement — its three shapes (ascending 2..A,
    descending A..2, and non-monotonic display lists like whist's
    A,2,..,K) cannot share one positional reading, so the expression
    function `rankIndex` deliberately ignores it and returns the
    canonical ladder (tests/test_orders.py pins that contract). This
    helper exists for FUTURE rulesets that declare a real ranking and
    want it honored positionally (list order = low to high); rulesets
    that declare no such order get the canonical ladder.
    """
    orders = ruleset.get("orders", {}) if hasattr(ruleset, "get") else {}
    declared = orders.get(order)
    if isinstance(declared, list) and rank in declared:
        return declared.index(rank)
    return rank_index(order, rank)


def _suit_color(suit: str) -> str:
    return "R" if suit in ("H", "D") else "B"


def _run_length(state: GameState, cards: Any, order: str, suit: str) -> int:
    """The longest run of consecutive ranks of `suit` among `cards` (decision 0056).

    The run order is the ruleset's declared `order` (read positionally via
    `rank_index_for`), aces low with no wrap unless the order says otherwise.
    Piquet's sequence declaration needs this: the fold primitives cannot order
    a hand's ranks (no sort), so the run length is computed here.
    """

    def _rank(card: str) -> str:
        return card[:2] if card[:2] in ("10", "NB") else card[0]

    positions = sorted(
        rank_index_for(state.ruleset, order, _rank(card)) for card in cards if card[-1] == suit
    )
    best = run = 1 if positions else 0
    for i in range(1, len(positions)):
        run = run + 1 if positions[i] == positions[i - 1] + 1 else 1
        best = max(best, run)
    return best


def _seat_of(v: Any) -> Seat:
    return int(v)


def _zone_of_card(state: GameState, card: str) -> Any:
    """The zone id that holds `card`, preferring the player on turn's own zone.

    A card id is not unique across a multi-deck game (spite-and-malice's two
    decks hold two aces of diamonds), and the audited rulesets'
    `available(c, seat)` reads `zoneOf(c) == 'hand'` for the card the seat on
    turn is picking from its own hand — so the turn seat's seat-scoped zone
    wins over a shared zone, and a shared zone wins over another seat's.
    """
    turn_seat = (state.mech.get("turn_play", {}) or {}).get("seat", 0)
    for (zid, owner), zone in state.zones.entries.items():
        if card in zone.cards and state.zones.scopes.get(zid) == "seat" and owner == turn_seat:
            return zid
    for (zid, _owner), zone in state.zones.entries.items():
        if card in zone.cards and state.zones.scopes.get(zid) != "seat":
            return zid
    for (zid, _owner), zone in state.zones.entries.items():
        if card in zone.cards:
            return zid
    return None


def build_ctx(state: GameState, rng: random.Random | None = None) -> tuple[GameState, EvalContext]:
    """Build the expression environment for `state`. `let` bindings mutate the
    returned context's functions dict; the state comes back (possibly unchanged)."""
    lookup_names: dict[str, Any] = {
        "dealer": state.dealer,
        "deal_index": state.deal_index,
        "leftOfDealer": (state.dealer + 1) % state.num_seats,
    }
    # Proposal 0005: card-based partnerships. When the ruleset assigns teams
    # at runtime ("teams": "assigned"), a seat's team is the value of the
    # designated seat-scoped var (default name `team`) — set by ordinary
    # effects from the dealt hands. Unset seats read as their own team, so a
    # ruleset that never assigns behaves like a per-seat team table.
    assigned_var: str | None = None
    if state.ruleset.get("players", {}).get("teams") == "assigned":
        declared = state.ruleset.get("vars", {})
        if "team" in declared and state.var_scope.get("team") == "seat":
            assigned_var = "team"
        else:
            assigned_var = next(
                (
                    name
                    for name, spec in declared.items()
                    if spec.get("scope", "").startswith("seat") and spec.get("assigns", False)
                ),
                None,
            )

    def lookup(name: str) -> Any:
        if name in lookup_names:
            return lookup_names[name]
        if name == "options":
            return _VarView(state, "options")
        if name == "match":
            return _VarView(state, "match")
        if name == "deal":
            return _DealView(state)
        if name in ("seat", "team"):
            return _VarView(state, name)
        if name == "trick":
            return _TrickView(state)
        if name == "lastTrick":
            return _LastTrickView(state)
        if name == "skat":
            return _ZoneView(state, "skat")
        raise KeyError(f"unknown name {name!r}")

    functions: dict[str, Any] = {
        "seats": lambda: list(range(state.num_seats)),
        "teams": lambda: list(range(state.num_teams)),
        "left": _left(state),
        "partner": _partner(state, assigned_var),
        "team": _team_fn(state, assigned_var),
        "opponents": _opponents(state, assigned_var),
        "rankIndex": rank_index,
        "colorOf": _suit_color,
        "isRed": lambda suit: _suit_color(suit) == "R",
        # runLength(cards, order, suit): the longest run of consecutive ranks
        # of `suit` among `cards` under the ruleset's declared `order` (decision
        # 0056: Piquet's sequence declaration). The fold primitives cannot order
        # a hand's ranks (no sort), so a hand/meld run length needs this.
        "runLength": lambda cards, order, suit: _run_length(state, cards, order, suit),
        # cardId(rank, suit): build a card id from a rank and a suit (decision
        # 0057: Bezique's trump-dependent melds name their cards from
        # deal.trump, and the DSL has no string concatenation).
        "cardId": lambda rank, suit: f"{rank}{suit}",
        "int": lambda v: int(v),
        "holderOf": lambda cid: _holder_of(state, cid),
        "meldTotal": lambda: int(state.mech.get("meld_total", 0)),
        "isGin": lambda s: bool(
            state.mech.get("meld_kind") == "gin" and state.mech.get("winner") == int(s)
        ),
        # meldKind(): the winning meld's kind ("gin" / "knock" / "chinchon"),
        # so a score effect can tell a chinchón win from a gin or knock win.
        "meldKind": lambda: state.mech.get("meld_kind"),
        # melds(seat): the seat's meld zone, as a list of card lists (one
        # per laid meld is not tracked, so the whole zone is one meld).
        "melds": lambda s: [list(state.zones.cards_of("meld", int(s)))],
        # loser(): gin's score rule needs the non-winner of a two-seat deal.
        "loser": lambda: state.mech.get(
            "loser",
            (int(state.mech["winner"]) + 1) % state.num_seats if "winner" in state.mech else None,
        ),
        "hand": lambda s: list(state.zones.cards_of("hand", int(s))),
        "handCount": lambda s: len(state.zones.cards_of("hand", int(s))),
        # layout(seat): the seat's face-down layout zone (golf GLF-4.1).
        "layout": lambda s: list(state.zones.cards_of("layout", int(s))),
        "zone": lambda zid, owner=None: list(
            state.zones.cards_of(
                str(zid),
                # The owner may be a seat index, a bare `seat` name (the
                # player on turn — russian-bank writes zone(chosen.from, seat)),
                # or a seat expression; resolve anything non-int to the turn
                # seat rather than crashing on int().
                int(owner)
                if isinstance(owner, int)
                else (state.mech.get("turn_play", {}) or {}).get("seat", 0)
                if owner is not None and not isinstance(owner, (int, str))
                else int(owner)
                if owner is not None
                else None,
            )
        ),
        "pile": lambda s=None: list(state.zones.cards_of("pile", int(s))) if s is not None else [],
        "table": lambda: list(state.zones.cards_of("table", None)),
        "stock": lambda: list(state.zones.cards_of("stock", None)),
        "zoneCount": lambda zid, owner=None: len(
            state.zones.cards_of(zid, int(owner) if owner is not None else None)
        ),
        # zoneAll(zid): every instance of a zone id, owner included — the
        # columned tableau (owners 0..n) counts whole, not one column.
        "zoneAll": lambda zid: [
            card
            for (_zid, _owner), zone in state.zones.entries.items()
            if _zid == zid
            for card in zone.cards
        ],
        "stockCount": lambda: len(state.zones.get("stock").cards),
        "dealtHands": lambda: [
            list(state.zones.cards_of("hand", s)) for s in range(state.num_seats)
        ],
        "playedBy": lambda s: [c for seat, c in state.trick if seat == int(s)],
        "tricksWon": lambda t: _tricks_won(state, int(t)),
        "winner": lambda: state.mech.get(
            "winner",
            state.mech.get("last_trick_winner"),
        ),
        "foundations": lambda: _foundations_cards(state),
        "foundation": lambda s: tuple(state.zones.get("foundation", int(s)).cards),
        "lastDealt": lambda: _last_dealt(state),
        # exchange.proposal (proposal 0019): completed proposal exchanges
        # this deal — Écarté's no-exchange special points read it.
        "exchanges": lambda: int(state.mech.get("proposal_exchanges", 0)),
        "proposals": lambda: int(state.mech.get("proposal_made", 0)),
        "rejections": lambda: int(state.mech.get("proposal_rejected", 0)),
        # scoreOrder (Piquet 0013, M19): the event-ordering primitive. The
        # engine records, per deal, the tick (move counter) at which each
        # seat's declaration / play score first crossed zero; scoredAt reads
        # the tick (or None), and scoredBefore compares two records.
        "scoredAt": lambda s, kind: _scored_at(state, int(s), str(kind)),
        "scoredBefore": lambda s, kind, o, kind2: _scored_before(
            state, int(s), str(kind), int(o), str(kind2)
        ),
        "nextActive": lambda s: int(s),
        # turn-play (audited catalogue, decision 0046): list/pile helpers.
        # Piles are listed bottom first, so the top card is the LAST element.
        # NOTE: the old `top(zid, owner)` function was removed — the audited
        # catalogue uses `top` as a let-bound CARD (the top of a pile) and
        # `last(zone(...))` for the pile's top card; a function named `top`
        # shadowed the let-binding and broke `c != top` comparisons.
        "last": lambda lst: lst[-1] if isinstance(lst, (list, tuple)) and lst else None,
        "lastN": lambda lst, n: (
            list(lst[-int(n) :]) if isinstance(lst, (list, tuple)) and n is not None else []
        ),
        "since": lambda lst, card: (
            list(lst[int(lst.index(card)) :])
            if isinstance(lst, (list, tuple)) and card in lst
            else []
        ),
        "adjacent": lambda lst: (
            [list(lst[i : i + 2]) for i in range(len(lst) - 1)]
            if isinstance(lst, (list, tuple))
            else []
        ),
        "concat": lambda a, b: (list(a) + list(b)) if isinstance(a, (list, tuple)) else [],
        "zoneOf": lambda card: _zone_of_card(state, card),
        "deck": lambda: list(deck_cards(state.ruleset.get("deck", {}))),
        "prevActive": lambda s: (int(s) - 1) % state.num_seats,
        "groups": lambda zid: [],  # grouped zones are not modelled
        "sum": lambda *vals: sum(
            sum(int(x) for x in v) if isinstance(v, (list, tuple)) else int(v) for v in vals
        ),
        "max": lambda *vals: max(
            max((int(x) for x in v), default=0) if isinstance(v, (list, tuple)) else int(v)
            for v in vals
        ),
        "contains": lambda lst, v: v in lst,
        "bridge": _BridgeHelpers(state),
        "cribbage": _CribbageHelpers(state),
        "scopa": _ScopaHelpers(state),
        "cassino": _CassinoHelpers(state),
        "count": lambda lst: len(lst),
    }

    def refresh(new_state: GameState) -> None:
        """Re-target every closure built against `state` at `new_state`.

        Closures capture the variable, not the value, so reassigning it here
        repoints the views and helper lambdas in one step. The scalar snapshot
        names (dealer and friends) are re-copied from the new state.
        """
        nonlocal state
        state = new_state
        lookup_names["dealer"] = state.dealer
        lookup_names["deal_index"] = state.deal_index
        lookup_names["leftOfDealer"] = (state.dealer + 1) % state.num_seats

    return state, EvalContext(lookup=lookup, functions=functions, refresh=refresh)


def _left(state: GameState) -> Any:
    rotation = state.ruleset.get("setup", {}).get("dealerRotation", "left")

    def fn(seat: Any, n: int = 1) -> int:
        step = n % state.num_seats
        if rotation == "right":
            step = -step
        # `seat` may be a bare name (the player on turn — russian-bank writes
        # left(seat, 1)); resolve a non-int to the turn seat.
        if not isinstance(seat, int):
            seat = (state.mech.get("turn_play", {}) or {}).get("seat", 0)
        return (int(seat) + step) % state.num_seats

    return fn


def _assigned_team(state: GameState, assigned_var: str | None, seat: int) -> int | None:
    """The seat's team from the assigned var (proposal 0005), or None when
    the var has no assignment for the seat yet (or no var is designated).
    The var declares initial "null"; 0 is a legitimate team, not a sentinel."""
    if assigned_var is None:
        return None
    value = state.vars["seat"].get(assigned_var, {}).get(seat)
    if value is None:
        return None
    try:
        return int(value) % state.num_teams
    except (TypeError, ValueError):
        return None


def _team_of(state: GameState, assigned_var: str | None) -> Any:
    def fn(seat: Any) -> int:
        # team(None) happens in rules (holderOf of an unheld card): 0, as before.
        if seat is None:
            return 0
        s = int(seat)
        if assigned_var is not None:
            assigned = _assigned_team(state, assigned_var, s)
            if assigned is not None:
                return assigned
        return s % state.num_teams if s is not None else 0

    return fn


def _team_fn(state: GameState, assigned_var: str | None) -> Any:
    return _team_of(state, assigned_var)


def _partner(state: GameState, assigned_var: str | None) -> Any:
    team_of = _team_of(state, assigned_var)

    def fn(seat: Any) -> int:
        s = int(seat)
        if state.num_teams == state.num_seats:
            return s  # no teams: everyone is their own partner
        mine = team_of(s)
        if assigned_var is not None:
            # The partner is the other seat mapped to the same team; with
            # more than two per team the first other member wins.
            for other in range(state.num_seats):
                if other != s and team_of(other) == mine:
                    return other
            return s
        return (s + state.num_seats // 2) % state.num_seats

    return fn


def _opponents(state: GameState, assigned_var: str | None) -> Any:
    team_of = _team_of(state, assigned_var)

    def fn(seat: Any) -> Any:
        s = int(seat)
        if state.num_teams == state.num_seats:
            out = [i for i in range(state.num_seats) if i != s]
        else:
            my_team = team_of(s)
            out = [i for i in range(state.num_seats) if team_of(i) != my_team]
        # One opponent means "the opponent" — rules index vars with it.
        return out[0] if len(out) == 1 else out

    return fn


def _holder_of(state: GameState, cid: str) -> Seat | None:
    for s in range(state.num_seats):
        if cid in state.zones.cards_of("hand", s):
            return s
    return None  # card is not in any hand (played or taken)


def _tricks_won(state: GameState, team: Team) -> int:
    own = state.mech.get("tricks_won", {}).get(team, 0)
    if own:
        return int(own)
    value = state.vars["team"].get("tricksWon", {}).get(team, 0)
    return int(value) if value is not None else 0


def _foundations_cards(state: GameState) -> list[Card]:
    out: list[Card] = []
    owner = 0
    while True:
        z = state.zones.get("foundation", owner)
        if not z.cards and owner > 0:
            break
        out.extend(z.cards)
        owner += 1
        if owner > 16:
            break
    return out


def _last_dealt(state: GameState) -> Card | None:
    return state.mech.get("lastDealt")


def _scored_at(state: GameState, seat: int, kind: str) -> int | None:
    """The tick at which `seat`'s `kind` score first crossed zero this deal
    (scoreOrder, Piquet 0013), or None if it never did."""
    order = state.mech.get("score_order", {})
    tick = order.get(seat, {}).get(kind)
    return int(tick) if tick is not None else None


def _scored_before(state: GameState, seat: int, kind: str, other: int, kind2: str) -> bool:
    """True when `seat`'s `kind` score was recorded strictly before `other`'s
    `kind2` score. An unrecorded score is never before a recorded one."""
    a = _scored_at(state, seat, kind)
    b = _scored_at(state, other, kind2)
    if a is None or b is None:
        return False
    return a < b


class _DealView:
    """deal.x reads: resolve the var's true storage scope, plus deal.index."""

    def __init__(self, state: Any) -> None:
        self._state = state

    def read(self, name: str) -> Any:
        if name == "index":
            return self._state.deal_index
        return _read_var(self._state, name)

    @property
    def index(self) -> int:
        value: int = int(self._state.deal_index)
        return value

    def __getitem__(self, key: Any) -> Any:
        return self.read(str(key))


def _read_var(state: Any, name: str) -> Any:
    """Read var `name` honoring its declared scope.

    Single-instance vars (match/deal scope) read as the scalar; per-seat/team
    vars read as the key->value table so `x[s]` indexing works.
    """
    scope = state.var_scope.get(name, "match")
    table = state.vars[scope].get(name, {})
    if scope in ("match", "deal"):
        return table.get(0)
    return table


class _LastTrickView:
    """lastTrick.winner — the winner of the most recently completed trick."""

    def __init__(self, state: GameState) -> None:
        self._state = state

    def read(self, name: str) -> Any:
        if name == "winner":
            value = self._state.mech.get("last_trick_winner")
            if value is None:
                raise ExprError("no completed trick yet")
            return value
        raise ExprError(f"unknown lastTrick member {name!r}")


class _ZoneView:
    """A named shared zone usable in folds: skat.sum(c, expr)."""

    def __init__(self, state: GameState, zone: str) -> None:
        self._state = state
        self._zone = zone

    def as_items(self) -> list[tuple[int, str]]:
        return [(i, c) for i, c in enumerate(self._state.zones.cards_of(self._zone, None))]


class _TrickView:
    def __init__(self, state: GameState) -> None:
        self._state = state

    def read(self, name: str) -> Any:
        if name == "number":
            return self._state.trick_number
        if name == "winner":
            return self._state.mech.get("trick_winner")
        raise ValueError(f"unknown trick member {name!r}")

    @property
    def number(self) -> int:
        return self._state.trick_number

    @property
    def winner(self) -> Any:
        return self._state.mech.get("trick_winner")

    def as_items(self) -> list[tuple[Any, Any]]:
        """The trick's (seat, card) pairs, in play order — supports folds."""
        return list(self._state.trick)

    def call_method(self, name: str, args: list[Any]) -> Any:
        """Trick-level set predicates (decision 0047: Klaverjassen roem).

        `trick.hasRun(order, suit, length)` is True when the trick's cards of
        `suit` contain `length` consecutive ranks under the ruleset's declared
        `order` (a roem run). `trick.hasFour(suit)` is True when four cards of
        `suit` are in the trick. These read the cards as a SET, which the
        fold primitives (sum/filter/exists) cannot express on their own.
        """
        state = self._state
        cards = [card for _seat, card in state.trick]
        if name == "hasRun":
            order, suit, length = str(args[0]), str(args[1]), int(args[2])

            # The rank token is two chars for "10"/"NB", else one char.
            def _rank(card: str) -> str:
                return card[:2] if card[:2] in ("10", "NB") else card[0]

            run_ranks = sorted(
                rank_index_for(state.ruleset, order, _rank(card))
                for card in cards
                if card[-1] == suit
            )
            if len(run_ranks) < length:
                return False
            return any(
                run_ranks[i + length - 1] - run_ranks[i] == length - 1
                for i in range(len(run_ranks) - length + 1)
            )
        if name == "hasFour":
            suit = str(args[0])
            return sum(1 for card in cards if card[-1] == suit) >= 4
        raise ValueError(f"unknown trick method {name!r}")


def shuffle_rng(state: GameState) -> random.Random:
    """Rebuild the seeded RNG from the state's recorded rng_state."""
    r = random.Random()
    if state.rng_state:
        r.setstate(state.rng_state)
    return r


def advance_rng(state: GameState, rng: random.Random) -> GameState:
    return replace(state, rng_state=rng.getstate())


class _CribbageHelpers:
    """Namespaced cribbage helpers (cribbage.pegPoints, cribbage.handScore)."""

    def __init__(self, state: Any) -> None:
        self._state = state

    def call_method(self, name: str, args: list[Any]) -> Any:
        from .countplay import hand_score, peg_points

        if name == "pegPoints":
            return peg_points(list(args[0]))
        if name == "handScore":
            starter = args[1] if len(args) > 1 else None
            is_crib = args[2] if len(args) > 2 else False
            return hand_score(list(args[0]), starter, bool(is_crib))
        raise ValueError(f"unknown cribbage helper {name!r}")


class _ScopaHelpers:
    """Namespaced scopa helpers (scopa.prime: denari-prime of a pile)."""

    def __init__(self, state: Any) -> None:
        self._state = state

    def call_method(self, name: str, args: list[Any]) -> Any:
        if name != "prime":
            raise ValueError(f"unknown scopa helper {name!r}")
        cards = list(args[0] or ())
        from .trick import _def_fn

        fn = _def_fn(self._state, "primeValue")
        total = sum(int(fn(c)) for c in cards)
        return 1 if total > 55 else 0  # prime = strictly more than half of 108


class _CassinoHelpers:
    """Namespaced cassino helpers (big/little casino pairs in a pile)."""

    def __init__(self, state: Any) -> None:
        self._state = state

    def call_method(self, name: str, args: list[Any]) -> Any:
        if name not in ("bigCasino", "littleCasino"):
            raise ValueError(f"unknown cassino helper {name!r}")
        pile = [str(x) for x in args[0] or ()]
        if name == "bigCasino":
            # K and Q of the SAME suit (CAS-4.1).
            return any(c[:1] == "K" and ("Q" + c[1:]) in pile for c in pile)
        # littleCasino: K and Q of DIFFERENT suits (CAS-4.2).
        for c in pile:
            if c[:1] == "K":
                other = any(q[:1] == "Q" and q[1:] != c[1:] for q in pile)
                if other:
                    return True
        return False


class _BridgeHelpers:
    """Namespaced bridge scoring helpers (bridge.score, bridge.honors)."""

    def __init__(self, state: Any) -> None:
        self._state = state

    def call_method(self, name: str, args: list[Any]) -> Any:
        fn = getattr(self, name, None)
        if fn is None:
            raise ValueError(f"unknown bridge helper {name!r}")
        return fn(*args)

    def score(
        self, contract: str, declarer_tricks: int, vulnerable: bool, variant: str = "rubber"
    ) -> dict[str, Any]:
        """Rubber-style contract scoring: below/above/defenders."""
        level = int(contract[0]) if contract and contract[0].isdigit() else 0
        strain = contract[1:] if contract else "C"
        doubled = self._state.mech.get("doubling", "none")
        mult = 4 if doubled == "redouble" else 2 if doubled == "double" else 1
        needs = 6 + level
        made = declarer_tricks >= needs
        if made:
            over = declarer_tricks - needs
            per = 20 if strain in ("C", "D") else 30
            base = level * per
            if strain == "NT":
                base = 40 + (level - 1) * 30
            below = base * mult
            over_points = over * per if mult == 1 else over * (100 if mult == 2 else 200)
            above = over_points
            if below >= 100:
                above += 500 if vulnerable else 300
            else:
                above += 50
            if level == 7:
                above += 1000 if vulnerable else 500
            elif level == 6:
                above += 750 if vulnerable else 500
            if variant == "chicago":
                above += 100 if made and level < 4 else 0
            return {"below": below, "above": above, "total": below + above, "defenders": 0}
        down = needs - declarer_tricks
        penalty = down * (100 if vulnerable else 50)
        if mult > 1:
            penalty = down * (200 if vulnerable else 100) * (2 if mult == 4 else 1)
        return {"below": 0, "above": 0, "total": 0, "defenders": penalty}

    def honors(self, hands: Any, strain: str, team: int) -> int:
        """Honors bonus: 100 for 4, 150 for all 4 A/K/Q/J/10 of the trump suit."""
        cards = hands[int(team)] if hands else []
        suit = "" if strain == "NT" else strain
        honors = [c for c in cards if c[-1] == suit and c[:-1] in ("A", "K", "Q", "J", "10")]
        if strain == "NT":
            honors = [c for c in cards if c[:-1] == "A"]
        return 150 if len(honors) >= 4 else 100 if len(honors) == 4 else 0
