"""exchange.purge: the Pedro purge-and-replenish (decision 0023).

The purge is forced — a player discards every card that does not match
`keepIf` and draws back to `refillTo` — so the phase is automatic (one
no-choice move, like score). The dealer's replenish is special: the dealer
takes ALL trumps left in the talon (every card matching `takeAllIf`) plus
enough fillers to reach `fillTo`, so the dealer's hand may exceed `fillTo`.

Params:
  keepIf    a per-card expression (binds `c` and `card` to the card, `seat`
            to its owner) naming the cards a player keeps; everything else
            is purged.
  talon     the zone the replenish draws from (default "talon").
  refillTo  the hand size a non-dealer is refilled to (default 6).
  dealer    optional {"takeAllIf": <per-card expr>, "fillTo": <int>}: the
            dealer keeps matching trumps from the talon plus fillers.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any

from .context import build_ctx
from .engine import applier, handler
from .expr import EvalContext, evaluate_source
from .trick import _load_defs


def _params(state: Any) -> dict[str, Any]:
    from .engine import _current_phase

    params: dict[str, Any] = _current_phase(state).get("params", {})
    return params


def _card_keeps(state: Any, expr: str, card: Any, seat: int) -> bool:
    """Evaluate a per-card keep expression with `c`/`card` bound."""
    state, ctx = build_ctx(state)
    _load_defs(state, ctx)
    inner = EvalContext(
        lookup=lambda n: card if n in ("c", "card") else (seat if n == "seat" else ctx.lookup(n)),
        functions=ctx.functions,
    )
    try:
        return bool(evaluate_source(str(expr), inner))
    except Exception:
        # A malformed expression must not silently purge everything; keep.
        return True


def legal_purge_moves(state: Any, phase: dict[str, Any]) -> list[dict[str, Any]]:
    # The purge is forced: one automatic move runs the whole phase.
    return [{}]


def apply_purge_move(state: Any, move: dict[str, Any], rng: Any) -> Any:
    params = _params(state)
    keep_expr = str(params.get("keepIf", "true"))
    talon_id = str(params.get("talon", "talon"))
    refill_to = int(params.get("refillTo", 6))
    dealer_spec = params.get("dealer")
    zones = state.zones
    discard_id = str(params.get("discardTo", "discard"))

    def _replenish(st: Any, seat: int, keep: list[Any], target: int) -> Any:
        need = target - len(keep)
        zones_ = st.zones
        if need > 0:
            avail = len(zones_.get(talon_id, None).cards)
            need = min(need, avail)
            source, drawn = zones_.get(talon_id, None).take_top(need)
            zones_ = zones_.put(talon_id, None, source)
            keep = keep + list(drawn)
        zones_ = zones_.put(
            "hand", seat, zones_.get("hand", seat).clear().extend(tuple(keep), True)
        )
        return replace(st, zones=zones_)

    # Phase 1: every seat purges its non-trumps (the discard pile grows;
    # each hand is left holding only its kept trumps).
    for seat in range(state.num_seats):
        hand = list(zones.cards_of("hand", seat))
        keep = [c for c in hand if _card_keeps(state, keep_expr, c, seat)]
        drop = [c for c in hand if not _card_keeps(state, keep_expr, c, seat)]
        if drop:
            zones = zones.put(
                discard_id, None, zones.get(discard_id, None).extend(tuple(drop), False)
            )
        zones = zones.put("hand", seat, zones.get("hand", seat).clear().extend(tuple(keep), True))
        state = replace(state, zones=zones)

    # Phase 2: the dealer takes ALL trumps left in the talon plus enough
    # fillers to reach fillTo (the dealer's hand may exceed fillTo). This
    # runs before the other seats refill so trumps are not consumed first.
    if isinstance(dealer_spec, dict):
        dealer = int(state.dealer)
        take_expr = str(dealer_spec.get("takeAllIf", keep_expr))
        fill_to = int(dealer_spec.get("fillTo", refill_to))
        keep = list(zones.cards_of("hand", dealer))
        talon_cards = list(zones.get(talon_id, None).cards)
        trumps = [c for c in talon_cards if _card_keeps(state, take_expr, c, dealer)]
        others = [c for c in talon_cards if c not in trumps]
        remaining = list(others)
        drawn = list(trumps)
        need = fill_to - (len(keep) + len(trumps))
        if need > 0:
            drawn += remaining[:need]
            remaining = remaining[need:]
        new_talon = tuple(remaining)
        zones = zones.put(
            talon_id, None, zones.get(talon_id, None).clear().extend(new_talon, False)
        )
        zones = zones.put(
            "hand", dealer, zones.get("hand", dealer).clear().extend(tuple(keep + drawn), True)
        )
        state = replace(state, zones=zones)

    # Phase 3: the other seats refill to refillTo from what is left.
    for seat in range(state.num_seats):
        if isinstance(dealer_spec, dict) and seat == state.dealer:
            continue
        keep = list(zones.cards_of("hand", seat))
        need = refill_to - len(keep)
        if need > 0:
            avail = len(zones.get(talon_id, None).cards)
            need = min(need, avail)
            source, drawn = zones.get(talon_id, None).take_top(need)
            zones = zones.put(talon_id, None, source)
            keep = keep + list(drawn)
        zones = zones.put("hand", seat, zones.get("hand", seat).clear().extend(tuple(keep), True))
        state = replace(state, zones=zones)

    state = replace(
        state,
        mech={**state.mech, "purged": True},
        log=state.log + ({"event": "purge"},),
    )
    return state


def purge_done(state: Any) -> bool:
    return bool(state.mech.get("purged"))


handler("exchange.purge")(legal_purge_moves)
applier("exchange.purge")(apply_purge_move)
