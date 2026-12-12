"""Trick-play mechanic: one of the interpreter's core phases."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .context import build_ctx
from .effects import run_effects
from .engine import MoveError, applier, handler
from .expr import EvalContext, evaluate, evaluate_source
from .state import Card, GameState, Seat


def _suit_of(state: GameState, card: Card, params: dict[str, Any], ctx: Any) -> str:
    """Effective suit, honoring a suitOf def (euchre's left bower).

    Tarot extension (proposal 0015): TrumpN and Fool belong to a trump
    set, not to a suit — their effective suit is the literal "trump" so a
    ruleset can declare `trump: "trump"` and compare them by strength.
    """
    if card == "Fool" or card.startswith("Trump"):
        return "trump"
    card_suit = card[-1]
    suit_of = params.get("suitOf")
    if suit_of:
        fn = _def_fn(state, str(suit_of))
        return str(fn(card))
    return card_suit


def _def_body(state: GameState, ref: str) -> Any:
    """Parse a def reference like 'suitOf' into a call node body we can eval."""
    from .expr import parse

    name = str(ref).split("(")[0].strip()
    defs = state.ruleset.get("defs", {})
    for key, body in defs.items():
        if key.split("(")[0].strip() == name:
            return parse(body)
    raise MoveError(f"unknown def {name!r}")


def _strength_of(state: GameState, card: Card, params: dict[str, Any], ctx: Any) -> int:
    strength = params.get("strength")
    if not strength:
        from .context import rank_index

        if card == "Fool":
            return 0
        if card.startswith("Trump"):
            return int(card[len("Trump") :])
        rank = card[:2] if card.startswith("10") else card[0]
        return rank_index("natural", rank)
    fn = _def_fn(state, str(strength))
    return int(fn(card))


def _strength_of_card(state: GameState, card: Card, params: dict[str, Any]) -> int:
    """Strength wrapper usable without a live expression context."""
    return _strength_of(state, card, params, None)


def _def_fn(state: GameState, ref: str) -> Any:
    """A callable for a ruleset def, with defs loaded so defs can call defs."""

    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    name = str(ref).split("(")[0].strip()
    fn = ctx.functions.get(name)
    if fn is None:
        # Reserved name with no def: rank within the dealt deck's own ranks
        # (order-preserving against the base deck, e.g. the euchre pack
        # 9,10,J,Q,K,A — so within-suit 10 beats 9 but A is still top).
        if name == "strength":
            ranks = _deck_rank_order(state)
            if ranks is not None:
                return lambda c: ranks.index(c[:-1] if c.startswith("10") else c[0])
        raise MoveError(f"unknown def {name!r}")
    return fn


def _deck_rank_order(state: GameState) -> list[str] | None:
    from .state import BASE_DECKS

    deck = dict(state.ruleset.get("deck", {})) if isinstance(state.ruleset, dict) else {}
    base = deck.get("base")
    ranks = BASE_DECKS.get(str(base), (None, None))[0] if base else None
    return list(ranks) if ranks else None


def _first_leader(state: GameState, params: dict[str, Any]) -> int:
    expr = params.get("firstLeader")
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    return int(evaluate_source(str(expr), ctx))


def _active_seats(state: GameState, params: dict[str, Any]) -> list[Seat]:
    expr = params.get("activeSeats", "seats()")
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    value = evaluate_source(str(expr), ctx)
    return [int(s) for s in value]


def _dummy_spec(state: GameState, params: dict[str, Any]) -> dict[str, Any] | None:
    """The dummy spec: one controlled seat (`seat`) or several (`seats`,
    Preferans play-in-the-light, decision 0024) played by one `controlledBy`
    controller. Returns {"seats": [...], "controller": int} — a list even for
    the single-seat form, so the move generation has one shape."""
    spec = params.get("dummy")
    if not spec:
        return None
    state2, ctx = build_ctx(state)
    _load_defs(state, ctx)
    controller = evaluate_source(str(spec.get("controlledBy", "")), ctx)
    if controller is None:
        # No controller (Preferans: no whister was named, so no play in the
        # light) — the dummy is inert this deal.
        return None
    if "seats" in spec:
        seats = [int(evaluate_source(str(s), ctx)) for s in spec["seats"]]
    else:
        seats = [int(evaluate_source(str(spec.get("seat", "")), ctx))]
    return {"seats": seats, "controller": int(controller)}


def _dummy_open(state: GameState, spec: dict[str, Any]) -> bool:
    """Reveal/control starts after the opening lead (revealAfter)."""
    return len(state.log) > 0 and any(e.get("event") == "play" for e in state.log)


def legal_trick_moves(state: GameState, phase: dict[str, Any]) -> list[dict[str, Any]]:
    params = phase.get("params", {})
    trick = state.trick
    leader_seat = state.mech.get("leader")
    if leader_seat is None and not trick:
        try:
            leader_seat = _first_leader(state, params)
        except Exception:
            leader_seat = None
    if leader_seat is None:
        leader_seat = state.dealer  # fall back: dealer leads
    turn_seat = _next_to_play(state, params, leader_seat if not trick else None)
    if turn_seat is None:
        return []
    hand = state.zones.cards_of("hand", turn_seat)
    allowed = _legal_cards(state, params, hand, turn_seat, trick)
    dummy = _dummy_spec(state, params)
    if dummy and turn_seat in dummy["seats"] and _dummy_open(state, dummy):
        # A controlled seat's cards are played by its controller: moves carry
        # the controller as 'seat' plus 'dummy' = the exposed seat. The
        # `seats` list (Preferans play-in-the-light, decision 0024) lets one
        # controller play several hands; the single-seat form is one entry.
        return [{"seat": dummy["controller"], "dummy": turn_seat, "play": c} for c in allowed]
    moves: list[dict[str, Any]] = [{"seat": turn_seat, "play": c} for c in allowed]
    # Proposal 0015 (M14): two-phase trick play — the optional second card.
    # A seat that has already played in this trick may add a second card (a
    # "handful") or decline with `pass`; the trick ends when every active
    # seat has played and declined (or has no card left).
    phase2 = params.get("phase2")
    if isinstance(phase2, dict) and phase2.get("optional"):
        played_seats = {s for s, _ in trick}
        if turn_seat in played_seats:
            extra = [c for c in allowed if c not in {pc for ps, pc in trick if ps == turn_seat}]
            if extra:
                moves.extend({"seat": turn_seat, "play": c, "phase": 2} for c in extra)
            if len(state.zones.cards_of("hand", turn_seat)) > 0:
                moves.append({"seat": turn_seat, "pass": True, "phase": 2})
    # Proposal 0011/0016: a player-initiated mid-deal closing of the stock
    # (Schnapsen/Sixty-Six). One extra move on the leader's turn; the applier
    # runs its `sets` and logs the event.
    close_spec = params.get("closeStock")
    if (
        isinstance(close_spec, dict)
        and not trick
        and _play_expr(state, params, str(close_spec.get("allowed", "true")), "", turn_seat, trick)
    ):
        moves.append({"seat": turn_seat, "close": True})
    # Decision 0057 (Bezique): the trick winner may declare a meld from hand,
    # one meld per trick, before the Close. `meldDeclare` lists the legal melds
    # (each a list of cards from the seat's hand); the applier moves them to the
    # meld zone and scores them against the per-card reuse ledger.
    meld_spec = params.get("meldDeclare")
    if isinstance(meld_spec, dict) and not trick:
        winner = state.mech.get("last_trick_winner")
        if winner == turn_seat and _play_expr(
            state, params, str(meld_spec.get("allowed", "true")), "", turn_seat, trick
        ):
            for kind, meld, points in _legal_meld_declarations(state, params, turn_seat):
                moves.append({"seat": turn_seat, "meld": meld, "meldKind": kind, "points": points})
    # Proposal 0009 (M18, Brisca): mid-trick, out-of-turn conditional
    # actions. A `midTrick` block offers calls to ANY seat whose `allowed`
    # holds (not only on the acting seat's turn):
    #   exchange — the seat's `give` cards leave its hand for a zone and its
    #     `take` cards come back (the seven-of-trumps exchange); offered
    #     while a trick is being played.
    #   force (the arrastre) — offered to the LEADER on their LEAD (an empty
    #     trick) holding the trigger card; it forces every seat that has not
    #     yet played in the trick to play a card matching `forceExpr` (their
    #     best trump), gated in _legal_cards via mech["midtrick_force"].
    mid = params.get("midTrick")
    if isinstance(mid, dict):
        moves.extend(_mid_trick_moves(state, params, mid, trick))
    return moves


def _mid_trick_moves(
    state: GameState,
    params: dict[str, Any],
    mid: dict[str, Any],
    trick: tuple[tuple[Seat, Card], ...],
) -> list[dict[str, Any]]:
    """The out-of-turn calls a `midTrick` block offers (0009)."""
    out: list[dict[str, Any]] = []
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    ex = mid.get("exchange")
    if isinstance(ex, dict) and trick:
        for seat in range(state.num_seats):
            inner = EvalContext(lookup=_seat_lookup(ctx, seat), functions=ctx.functions)
            if str(ex.get("allowed", "true")) != "true" and not _truthy(
                evaluate_source(str(ex["allowed"]), inner)
            ):
                continue
            out.append({"seat": seat, "call": "exchange"})
    force = mid.get("force")
    if isinstance(force, dict) and not trick:
        # The arrastre fires on the leader's lead of the trigger card.
        leader_seat = state.mech.get("leader")
        if leader_seat is None:
            leader_seat = _first_leader(state, params)
        if leader_seat is not None:
            inner = EvalContext(lookup=_seat_lookup(ctx, leader_seat), functions=ctx.functions)
            if str(force.get("allowed", "true")) == "true" or _truthy(
                evaluate_source(str(force["allowed"]), inner)
            ):
                out.append({"seat": int(leader_seat), "call": "force"})
    return out


def _seat_lookup(ctx: Any, seat: Seat) -> Any:
    """An eval lookup with `seat` bound to the acting seat (proposal 0006)."""

    def lookup(name: str) -> Any:
        return seat if name == "seat" else ctx.lookup(name)

    return lookup


def _truthy(value: Any) -> bool:
    from .expr import _truthy as _t

    return _t(value)


def _apply_mid_trick(state: GameState, move: dict[str, Any], params: dict[str, Any]) -> GameState:
    """Run a mid-trick out-of-turn call (proposal 0009)."""
    mid = params.get("midTrick", {})
    seat = int(move["seat"])
    call = str(move["call"])
    if call == "exchange":
        ex = mid.get("exchange", {})
        state, ctx = build_ctx(state)
        _load_defs(state, ctx)
        give = _selected_cards(
            state, {"from": ex.get("from", "hand"), "cards": ex.get("give", "all")}, ctx
        )
        state = _move_cards(state, seat, give, ex.get("to", "discard"), ex.get("toSeat"))
        take_spec = ex.get("take", "top(1)")
        take_from = ex.get("takeFrom", "stock")
        take = _selected_cards(state, {"from": take_from, "cards": take_spec}, ctx)
        state = _move_cards(
            state, seat, (), ex.get("to", "discard"), None, take=take, take_from=take_from
        )
        state = replace(
            state,
            log=state.log + ({"event": "midTrickExchange", "seat": seat},),
        )
        return state
    if call == "force":
        # The arrastre: mark the trick forced so the remaining seats must
        # play a card matching forceExpr (gated in _legal_cards).
        force = mid.get("force", {})
        state = replace(
            state,
            mech={**state.mech, "midtrick_force": str(force.get("forceExpr", "true"))},
            log=state.log + ({"event": "arrastre", "seat": seat},),
        )
        return state
    raise MoveError(f"unknown mid-trick call {call!r}")


def _move_cards(
    state: GameState,
    seat: Seat,
    give: tuple[Card, ...],
    to_zone: str,
    to_seat: Any,
    take: tuple[Card, ...] = (),
    take_from: str | None = None,
) -> GameState:
    """Move `give` cards from the seat's hand to `to_zone`, and move `take`
    cards from `take_from` into the seat's hand (the seven exchange: the 7
    of trump out, the turned trump card in). The take REMOVES from its
    source — leaving them there would mint a card (conservation drift)."""
    zones = state.zones
    hand = zones.get("hand", seat)
    if give:
        hand = hand.remove_all(give)
    zones = zones.put("hand", seat, hand)
    if give:
        dest = zones.get(to_zone, None)
        zones = zones.put(to_zone, None, dest.extend(give, True))
    if take and take_from:
        source, drawn = zones.get(take_from, None).take_top(len(take))
        zones = zones.put(take_from, None, source)
        zones = zones.put("hand", seat, zones.get("hand", seat).extend(drawn, True))
    return replace(state, zones=zones)


def _selected_cards(state: GameState, move: dict[str, Any], ctx: Any) -> tuple[Card, ...]:
    from .effects import _selected_cards as _sel

    return _sel(state, move, ctx)


def _legal_meld_declarations(
    state: GameState, params: dict[str, Any], seat: Seat
) -> list[tuple[str, list[str], int]]:
    """The (kind, cards, points) melds the seat may declare now (Bezique, 0057).

    A ruleset names its meld kinds in `meldDeclare.kinds`: each kind maps to
    {cards: [...], points: N}, where `cards` is either a fixed list of card ids
    or a `cardsExpr` DSL expression evaluating to the list of card ids (the
    trump-dependent Bezique melds — the trump marriage and the trump sequence —
    name their cards from `deal.trump`). A legal meld is a kind whose cards the
    seat holds and none of whose cards has already scored in that kind — the
    per-card reuse ledger lives in `mech["meld_ledger"]`: a mapping card id ->
    the kinds it has scored in. A card may score a second time only in a
    different kind.
    """
    spec = params.get("meldDeclare", {})
    kinds: dict[str, dict[str, Any]] = spec.get("kinds", {})
    hand = set(state.zones.cards_of("hand", seat))
    ledger: dict[str, list[str]] = state.mech.get("meld_ledger", {})
    state2, ctx = build_ctx(state)
    _load_defs(state2, ctx)
    out: list[tuple[str, list[str], int]] = []
    for kind, decl in kinds.items():
        if "cardsExpr" in decl:
            cards = [str(c) for c in evaluate_source(str(decl["cardsExpr"]), ctx)]
        else:
            cards = [str(c) for c in decl.get("cards", [])]
        if not set(cards) <= hand:
            continue
        reused = [c for c in cards if kind in ledger.get(c, [])]
        if not reused:
            out.append((kind, cards, int(decl.get("points", 0))))
    return out


def _next_to_play(
    state: GameState, params: dict[str, Any], leader: Seat | None = None
) -> Seat | None:
    if not state.trick and leader is not None:
        # Opening lead of a trick goes to the leader (firstLeader / winner).
        if len(state.zones.cards_of("hand", leader)) > 0:
            return leader
    active = _active_seats(state, params)
    played = {s for s, _ in state.trick}
    # Rotation is clockwise from the leader (or dealer before the first lead),
    # not the lowest seat number: seat order matters.
    start = state.trick[0][0] if state.trick else (leader if leader is not None else state.dealer)
    order = [s for s in active if s >= start] + [s for s in active if s < start]
    for seat in order:
        if seat not in played and len(state.zones.cards_of("hand", seat)) > 0:
            return seat
    # Proposal 0015 (M14): two-phase trick play. Every seat has played its
    # first card; cycle back to any seat that has not yet taken its optional
    # second-card turn (played but not declined and still holding a card).
    phase2 = params.get("phase2")
    if isinstance(phase2, dict) and phase2.get("optional"):
        declined = set(state.mech.get("phase2_declined", ()))
        for seat in order:
            if (
                seat in played
                and seat not in declined
                and len(state.zones.cards_of("hand", seat)) > 0
            ):
                return seat
    return None


def _legal_cards(
    state: GameState,
    params: dict[str, Any],
    hand: tuple[Card, ...],
    seat: Seat,
    trick: tuple[tuple[Seat, Card], ...],
) -> list[Card]:
    follow = params.get("follow", {})
    if trick:
        led = trick[0][1][-1]
        suit_of = params.get("suitOf")
        if suit_of:
            ctx = None
            led_cards = [c for _s, c in trick]
            led = _suit_of(state, led_cards[0], params, ctx)
        matching = [c for c in hand if _suit_of(state, c, params, None) == led]
        if follow.get("mustFollow") and matching:
            allowed = list(matching)
        else:
            allowed = list(hand)
    else:
        allowed = list(hand)
    # Proposal 0015 (M14): the Excuse. The named card (the Fool) may be
    # played on any trick, excusing the player from following suit; it never
    # wins the trick (its strength is 0).
    excuse = params.get("excuse")
    if isinstance(excuse, dict) and excuse.get("card"):
        special = str(excuse["card"])
        if special in hand and special not in allowed:
            allowed = allowed + [special]
    if trick and str(follow.get("mode", "")) and _follow_gate(state, params, follow, seat):
        allowed = _overtake_filter(state, params, allowed, seat, trick, str(follow["mode"]))
    for spec_key in ("leadAllowed", "playAllowed"):
        spec = params.get(spec_key)
        if spec:
            expr = spec.get("expr")
            if expr:
                allowed = [c for c in allowed if _play_expr(state, params, expr, c, seat, trick)]
    # Proposal 0009 (M18, Brisca arrastre): a `force` call set
    # mech["midtrick_force"] to a card-class expression; every seat that has
    # not yet played in the current trick must play a card matching it (their
    # best trump, or best card if void of trump). The gate lifts when the
    # trick ends (_finish_trick clears the flag). The expression binds the
    # card as `c` (the where()-selector convention) via _force_expr.
    force_expr = state.mech.get("midtrick_force")
    if force_expr and trick:
        played = {s for s, _ in trick}
        if seat not in played:
            matching = [
                c for c in allowed if _force_expr(state, params, str(force_expr), c, seat, trick)
            ]
            if matching:
                allowed = matching
    if not trick and not allowed:
        allowed = list(hand)  # "otherwise": any — nothing legal by expr, allow all
    return allowed


def _follow_gate(
    state: GameState, params: dict[str, Any], follow: dict[str, Any], seat: Seat
) -> bool:
    """`follow.when` (default true) switches the overtake obligation on
    mid-deal — Schnapsen's strict play starts when the talon is gone or
    the stock is closed."""
    expr = follow.get("when")
    if not expr:
        return True
    return _play_expr(state, params, str(expr), "", seat, state.trick)


def _overtake_filter(
    state: GameState,
    params: dict[str, Any],
    allowed: list[Card],
    seat: Seat,
    trick: tuple[tuple[Seat, Card], ...],
    mode: str,
) -> list[Card]:
    """Proposal 0011/0016: a player who can beat the outstanding card must
    play one. Each candidate is tested by simulating the trick with the
    candidate appended and asking the ordinary trick-winner logic who wins —
    the same code that scores the trick for real, so trump, suitOf and
    strength need no second implementation.

    - `overtake` (Tute): beat the best card so far — the candidate must win
      the trick as it would stand after playing it.
    - `beatLed` (Schnapsen/Sixty-Six strict play, two seats): the led card
      is the only card out, so winning the simulated trick is beating the
      led card; a candidate that does not win may only be played when
      nothing in the (filtered) hand wins.
    """
    if not allowed:
        return allowed
    winners = [
        c
        for c in allowed
        if _trick_winner(replace(state, trick=trick + ((seat, c),)), params) == seat
    ]
    if mode == "beatLed":
        # The led card beats every candidate of the led suit that is lower;
        # discarding a non-led suit never "beats". Requiring winner == seat
        # is exactly "beat the led card or trump it".
        pass
    if winners and len(winners) < len(allowed):
        return winners
    return allowed


def _play_expr(
    state: GameState,
    params: dict[str, Any],
    expr: str,
    card: Card,
    seat: Seat,
    trick: tuple[tuple[Seat, Card], ...],
) -> bool:
    from .expr import EvalContext

    state, ctx = build_ctx(state)
    inner_lookup = dict(card=card, seat=seat)
    base = ctx.lookup

    def lookup(name: str) -> Any:
        if name in inner_lookup:
            return inner_lookup[name]
        return base(name)

    ctx2 = EvalContext(lookup=lookup, functions=ctx.functions)
    # defs used by the expr (penalty(c)) are in ctx.functions already if resolved;
    # ensure rule defs are loaded
    _load_defs(state, ctx2)
    try:
        result: bool = bool(evaluate_source(str(expr), ctx2))
        return result
    except Exception:
        return True


def _force_expr(
    state: GameState,
    params: dict[str, Any],
    expr: str,
    card: Card,
    seat: Seat,
    trick: tuple[tuple[Seat, Card], ...],
) -> bool:
    """Evaluate the arrastre's force expression with the card bound as `c`
    (the where()-selector convention, proposal 0009) and as `card`. Unlike
    _play_expr (which binds only `card` and lets a stray `c` error out to
    True), a force expression that fails to evaluate allows the card — the
    arrastre forces a class, and an unparseable class forces nothing."""
    from .expr import EvalContext

    state, ctx = build_ctx(state)
    inner_lookup = dict(card=card, c=card, seat=seat)
    base = ctx.lookup

    def lookup(name: str) -> Any:
        if name in inner_lookup:
            return inner_lookup[name]
        return base(name)

    ctx2 = EvalContext(lookup=lookup, functions=ctx.functions)
    _load_defs(state, ctx2)
    try:
        return bool(evaluate_source(str(expr), ctx2))
    except Exception:
        return True


def _balance_parens(source: str) -> str:
    """Drop unmatched ')' (and close leftover '(') outside quoted strings.

    The catalogue's captureValue chains in scopa/cassino carry one extra
    closing paren at the end — the data is otherwise well-formed, so the
    loader tolerates it instead of failing every capture game.
    """
    out: list[str] = []
    in_quote = False
    depth = 0
    for ch in source:
        if ch == "'":
            in_quote = not in_quote
        elif not in_quote:
            if ch == "(":
                depth += 1
            elif ch == ")":
                if depth == 0:
                    continue  # unmatched close: drop it
                depth -= 1
        out.append(ch)
    out.extend(")" * depth)  # close anything left open
    return "".join(out)


def _load_defs(state: GameState, ctx: Any) -> None:
    import re

    from .expr import parse

    defs = state.ruleset.get("defs", {})
    for key, body in defs.items():
        m = re.match(r"\s*([A-Za-z_]\w*)\s*\(", key)
        if not m:
            continue
        name = m.group(1)
        params = re.findall(r"(\w+):\s*\w+", key)
        if name in ctx.functions:
            continue

        def make(params: Any = params, body: Any = body, ctx: Any = ctx, state: Any = state) -> Any:
            def fn(*args: Any) -> Any:
                bind = dict(zip(params, args, strict=False))
                from .expr import EvalContext

                base = ctx.lookup
                # A def's parameter names shadow the global functions of the
                # same name INSIDE the body: klondike's fitsF(c, pile) reads
                # `pile.size()`, and the builtin `pile(seat)` function would
                # otherwise win the name lookup (evaluate checks functions
                # before lookup) and return a function instead of the pile.
                local_fns = {k: v for k, v in ctx.functions.items() if k not in bind}

                def lookup(n: str) -> Any:
                    if n in bind:
                        return bind[n]
                    return base(n)

                inner = EvalContext(lookup=lookup, functions=local_fns)
                return evaluate(parse(_balance_parens(body)), inner)

            return fn

        ctx.functions[name] = make()


def apply_trick_move(state: GameState, move: dict[str, Any], rng: Any) -> GameState:
    phase = _current_phase_of(state)
    params = phase.get("params", {})
    if move.get("call") in ("exchange", "force") and isinstance(params.get("midTrick"), dict):
        # Proposal 0009 (M18): a mid-trick, out-of-turn conditional action.
        return _apply_mid_trick(state, move, params)
    if move.get("close"):
        # Proposal 0011/0016: the player-initiated closing of the stock. The
        # move carries no card; it runs its ordinary var writes (e.g.
        # deal.closed) and logs, then the turn stays with the closing seat —
        # closing happens instead of leading, and the same seat still leads.
        close_spec = params.get("closeStock", {})
        sets = close_spec.get("sets", {})
        state, ctx = build_ctx(state)
        _load_defs(state, ctx)
        effects = [{"set": target, "to": value} for target, value in dict(sets).items()]
        state = run_effects(state, effects, ctx)
        state = replace(
            state,
            log=state.log + ({"event": "close", "seat": int(move["seat"])},),
        )
        return state
    # Proposal 0015 (M14): two-phase trick play — a declined second card.
    # The seat keeps its first card in the trick and is marked declined so
    # the turn cycle does not return to it; the trick ends when every active
    # seat has played and declined (or has no card left).
    if move.get("pass") and isinstance(params.get("phase2"), dict):
        seat = int(move["seat"])
        declined = list(state.mech.get("phase2_declined", ()))
        if seat not in declined:
            declined.append(seat)
        state = replace(state, mech={**state.mech, "phase2_declined": tuple(declined)})
        state = replace(
            state,
            log=state.log + ({"event": "phase2Decline", "seat": seat},),
        )
        if _next_to_play(state, params) is None:
            state = _finish_trick(state, params)
        return state
    controller = int(move["seat"])
    seat = int(move.get("dummy", controller))
    # Decision 0057 (Bezique): a meld declaration move. The move carries the
    # meld's cards; they leave the hand for the meld zone, the per-card reuse
    # ledger records the kind each card scored in, and the declared points are
    # added to the declaring seat's deal var.
    if "meld" in move:
        meld = [str(c) for c in move["meld"]]
        meld_zones = state.zones
        hand = meld_zones.get("hand", seat)
        meld_zones = meld_zones.put("hand", seat, hand.remove_all(tuple(meld)))
        meld_zone = meld_zones.get("meld", seat)
        meld_zones = meld_zones.put("meld", seat, meld_zone.extend(tuple(meld), True))
        state = replace(state, zones=meld_zones)
        ledger = {c: list(kinds) for c, kinds in state.mech.get("meld_ledger", {}).items()}
        kind = str(move.get("meldKind", ""))
        for c in meld:
            scored = ledger.setdefault(c, [])
            if kind and kind not in scored:
                scored.append(kind)
        state = replace(state, mech={**state.mech, "meld_ledger": ledger})
        points = int(move.get("points", 0))
        if points:
            state, ctx = build_ctx(state)
            _load_defs(state, ctx)
            from .expr import EvalContext

            base = ctx.lookup
            ctx2 = EvalContext(lookup=base, functions=ctx.functions)
            state = run_effects(
                state,
                [{"add": f"deal.meldPoints[{seat}]", "value": str(points)}],
                ctx2,
            )
        state = replace(
            state,
            log=state.log + ({"event": "meld", "seat": seat, "kind": kind, "points": points},),
        )
        return state
    card = str(move["play"])
    zones: Any = state.zones
    zones = zones.put("trick", None, zones.get("trick").add(card, True))
    hand = zones.get("hand", seat)
    zones = zones.put("hand", seat, hand.remove_all((card,)))
    state = replace(state, zones=zones, trick=state.trick + ((seat, card),))
    on_card = params.get("onCardPlayed", [])
    if on_card:
        state, ctx = build_ctx(state)
        _load_defs(state, ctx)
        from .expr import EvalContext

        base = ctx.lookup
        ctx2 = EvalContext(lookup=lambda n: card if n == "c" else base(n), functions=ctx.functions)
        state = run_effects(state, on_card, ctx2)
    entry: dict[str, Any] = {"event": "play", "seat": seat, "card": card}
    if seat != controller:
        entry["playedBy"] = controller
    state = replace(state, log=state.log + (entry,))
    if _next_to_play(state, params) is None:
        state = _finish_trick(state, params)
    return state


def _team_of_seat(state: GameState, seat: Seat) -> int:
    from .context import build_ctx

    # Proposal 0005: only assigned-team rulesets get state-dependent team
    # attribution here. Everything else keeps the pre-0005 behavior exactly
    # (the lookup raises for teams: none, falling back to seat % 2), so no
    # existing ruleset's scoring changes.
    if state.ruleset.get("players", {}).get("teams") == "assigned":
        try:
            state2, ctx = build_ctx(state)
            return int(evaluate_source(f"team({int(seat)})", ctx))
        except Exception:
            return seat % 2
    return seat % 2


def _current_phase_of(state: GameState) -> dict[str, Any]:
    from .engine import _current_phase

    return _current_phase(state)


def _finish_trick(state: GameState, params: dict[str, Any]) -> GameState:
    winner = _trick_winner(state, params)
    on_end = params.get("onTrickEnd", [])
    state = replace(state, mech={**state.mech, "trick_winner": winner, "leader": winner})
    if on_end:
        state, ctx = build_ctx(state)
        _load_defs(state, ctx)
        from .expr import EvalContext

        base = ctx.lookup
        ctx2 = EvalContext(lookup=base, functions=ctx.functions)
        state = run_effects(state, on_end, ctx2)
    num = state.trick_number + 1
    won = dict(state.mech.get("tricks_won", {}))
    wt = int(_team_of_seat(state, winner))
    won[wt] = won.get(wt, 0) + 1
    state = replace(state, mech={**state.mech, "tricks_won": won})
    state = replace(
        state,
        mech={**state.mech, "last_trick_winner": winner, "trick_winner": winner},
    )
    state = replace(state, trick=(), trick_number=num)
    # Reset the two-phase decline tracking for the next trick (proposal 0015)
    # and the arrastre's forced-play gate (proposal 0009): the force applies
    # to the trick it was called in, not the next one.
    state = replace(state, mech={**state.mech, "phase2_declined": (), "midtrick_force": None})
    state = replace(state, log=state.log + ({"event": "trick", "winner": winner},))
    # drawAfterTrick: the winner (then the loser) draws from the stock. A
    # `when` expression (proposal 0011/0016) turns the draw off mid-deal —
    # Schnapsen stops drawing once the stock is closed.
    draw_spec = params.get("drawAfterTrick")
    if draw_spec:
        when = draw_spec.get("when")
        if not when or _play_expr(state, params, str(when), "", winner, ()):
            state = _draw_after_trick(state, draw_spec, winner)
    # deal cycle over when all hands are empty (untilHandsEmpty)
    if params.get("tricks") == "untilHandsEmpty":
        if all(len(state.zones.cards_of("hand", s)) == 0 for s in range(state.num_seats)):
            state = replace(state, phase_index=len(state.ruleset["phases"]))  # leave phase
    return state


def _draw_after_trick(state: GameState, spec: dict[str, Any], winner: Seat) -> GameState:
    """Winner-then-loser draw from the stock (briscola BRI-2.4/2.5)."""
    order = spec.get("order", "winnerThenLoser")
    from_zone = str(spec.get("from", "stock"))
    count = int(spec.get("count", 1))
    losers: list[Seat] = [s for s in range(state.num_seats) if s != winner]
    loser = losers[0] if len(losers) == 1 else winner  # 2-seat default
    takers: list[Seat] = []
    if order == "winnerThenLoser":
        takers = [winner, loser]
    elif order == "loserThenWinner":
        takers = [loser, winner]
    for seat in takers:
        for _i in range(count):
            stock = state.zones.cards_of(from_zone)
            if not stock:
                empty_spec = params_on_stock_empty(state)
                if empty_spec:
                    draw = empty_spec.get("draw", {})
                    from2 = str(draw.get("from", "trumpCard"))
                    to_seat_expr = draw.get("toSeat", winner)
                    to_seat = loser if to_seat_expr == "loserOfLastTrick" else int(to_seat_expr)
                    cards = state.zones.cards_of(from2)
                    if cards:
                        card = cards[-1]
                        zones = state.zones.get(from2).take_top(1)[0]
                        state = _replace_zones(state, from2, zones)
                        state = _give_card(state, to_seat, card)
                break
            zones_after, taken = state.zones.get(from_zone).take_top(1)
            entries = dict(state.zones.entries)
            entries[(from_zone, None)] = zones_after
            from dataclasses import replace as _rep

            state = _rep(state, zones=_rep(state.zones, entries=entries))
            state = _give_card(state, seat, taken[0])
    return state


def params_on_stock_empty(state: GameState) -> dict[str, Any]:
    phase = state.ruleset["phases"][state.phase_index]
    return phase.get("params", {}).get("onStockEmpty", {}) or {}


def _replace_zones(state: GameState, zone_id: str, zone_after: Any) -> GameState:
    from dataclasses import replace as _rep

    entries = dict(state.zones.entries)
    entries[(zone_id, None)] = zone_after
    return _rep(state, zones=_rep(state.zones, entries=entries))


def _give_card(state: GameState, seat: Seat, card: Any) -> GameState:
    from dataclasses import replace as _rep

    hand = state.zones.get("hand", seat)
    entries = dict(state.zones.entries)
    entries[("hand", seat)] = hand.add(card, True)
    return _rep(state, zones=_rep(state.zones, entries=entries))


def _trick_winner(state: GameState, params: dict[str, Any]) -> Seat:
    params.get("winner", "highestOfLedSuit")
    trump_expr = params.get("trump", "none")
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    trump: str | None
    if trump_expr == "none":
        trump = None
    else:
        value = evaluate_source(str(trump_expr), ctx)
        trump = str(value) if value else None
    led = _suit_of(state, state.trick[0][1], params, None)
    best_seat, best_card = state.trick[0]
    for seat, card in state.trick[1:]:
        eff = _suit_of(state, card, params, None)
        if (
            trump
            and eff == trump
            and (led != trump or _suit_of(state, best_card, params, None) == trump)
        ):
            if _suit_of(state, best_card, params, None) != trump:
                best_seat, best_card = seat, card
                continue
            if _strength_of(state, card, params, None) > _strength_of(
                state, best_card, params, None
            ):
                best_seat, best_card = seat, card
        elif eff == led and _suit_of(state, best_card, params, None) != trump:
            if _strength_of(state, card, params, None) > _strength_of(
                state, best_card, params, None
            ):
                best_seat, best_card = seat, card
    return best_seat


handler("trick-play")(legal_trick_moves)
applier("trick-play")(apply_trick_move)
