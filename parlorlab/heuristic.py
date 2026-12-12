"""The seeded heuristic bidder (M22).

The naive-bidding exceptions (Pedro, Oh Hell, Contract Bridge) are recorded
because a uniformly random bidder overbids and the match never reaches its
target. This module is a SEEDED, DETERMINISTIC bidding policy: it counts the
seat's high cards and trumps and bids a level matched to that count, instead
of picking uniformly among the legal bids. It is a playtest OPTION — the
random player stays the default for every other check.

The policy is deliberately simple and rule-agnostic: it reads the legal bid
moves the auction offers (each with a `level` and optionally a `strain`),
estimates the acting seat's trick/point potential from its hand, and bids the
lowest level at or above that estimate, passing when no level is reachable.
Everything is seeded by the game's rng, so a replayed log reproduces the same
game.
"""

from __future__ import annotations

from typing import Any

from .state import GameState

_RANK = {
    "2": 2,
    "3": 3,
    "4": 4,
    "5": 5,
    "6": 6,
    "7": 7,
    "8": 8,
    "9": 9,
    "10": 10,
    "J": 11,
    "Q": 12,
    "K": 13,
    "A": 14,
}

# Oh Hell's bids are named tricks (zero..five); map a call name to its count.
_WORD_BIDS = {
    "zero": 0,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}


def _rank_of(card: str) -> int:
    return _RANK.get(card[:2] if card.startswith("10") else card[0], 0)


def _bid_count(move: dict[str, Any]) -> int | None:
    """The trick/point count a bid move commits to, or None when it is not a
    bid. A ladder/numeric bid carries `level`; a numericBid carries
    `param.count` (Preferans); Oh Hell's named-trick bids are the call name
    (zero..five)."""
    if move.get("call") == "bid":
        if "level" in move:
            return int(move["level"])
        param = move.get("param")
        if isinstance(param, dict) and "count" in param:
            return int(param["count"])
        return 0
    name = str(move.get("call", ""))
    if name in _WORD_BIDS:
        return _WORD_BIDS[name]
    return None


def _hand_potential(state: GameState, seat: int) -> int:
    """A crude trick/point estimate for the seat: high cards (J/Q/K/A) count
    as winners, plus a bonus for a long suit (a ruffing source). Seeded by
    nothing — it is a pure function of the hand, so the bid is deterministic
    given the deal."""
    hand = state.zones.cards_of("hand", seat)
    if not hand:
        return 0
    pts = sum(1 for c in hand if _rank_of(c) >= 11)
    from collections import Counter

    suits = Counter(c[-1] for c in hand)
    longest = max(suits.values()) if suits else 0
    # A long suit ruffs: each card beyond four is a potential trick.
    pts += max(0, longest - 4)
    return pts


def heuristic_bid(state: GameState, legal: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Pick a bid move with the heuristic policy, or None when the legal
    moves are not bids (the caller falls back to random play).

    Contract games punish overbidding (a set subtracts the contract), so the
    policy UNDERBIDS: it takes the lowest rung the auction offers whenever the
    hand has any strength, and passes only when the hand is worthless. That
    makes the minimum contract, which random play can fulfil; Pedro's ladder
    (7..14) then bids 7, Preferans' (6..10) bids 6, and Bridge's sparse
    [1, 7] ladder bids 1 instead of jumping to a hopeless grand. A hand with
    no high cards and no long suit passes (it cannot make even the minimum).
    """
    # Preferans' whist round: a defender chooses whist (play in the light) or
    # noWhist. Whisting takes on the dump penalty if the defenders set the
    # contract, so the policy whists only with a strong hand and passes
    # otherwise — a deterministic decision instead of a random one.
    calls = {m.get("call") for m in legal}
    if "whist" in calls and "noWhist" in calls:
        seat = int(legal[0].get("seat", 0))
        if _hand_potential(state, seat) >= 5:
            return next(m for m in legal if m.get("call") == "whist")
        return next(m for m in legal if m.get("call") == "noWhist")
    bids = [m for m in legal if _bid_count(m) is not None]
    if not bids:
        return None
    seat = int(bids[0].get("seat", 0))
    potential = _hand_potential(state, seat)
    cheapest = min(int(_bid_count(m) or 0) for m in bids)
    # The hand's ceiling: a contract a few rungs past the hand's own estimate
    # is still worth making (a contract is not a sure thing), but a ladder
    # that has climbed far past the hand stops it bidding rather than climb
    # into a hopeless contract.
    if potential <= 0 or cheapest > potential + 3:
        passes = [m for m in legal if m.get("call") == "pass"]
        return passes[0] if passes else None
    # Underbid: the lowest rung offered (the minimum commitment).
    return min(bids, key=lambda m: (int(_bid_count(m) or 0), str(m.get("strain", ""))))


# --- M24: the heuristic PLAY policy for contract games -------------------

from .trick import _strength_of_card, _suit_of  # noqa: E402


def _current_trick_winner(state: GameState, params: dict[str, Any]) -> int | None:
    """The seat currently winning the trick (None when empty), by the
    ruleset's own winner rule."""
    from .trick import _trick_winner

    try:
        return int(_trick_winner(state, params))
    except Exception:
        return None


def _contract_seat(state: GameState) -> int | None:
    """The declarer's seat (deal.declarer), or None when unset."""
    try:
        dec = state.vars["deal"].get("declarer", {})
        v = dec.get(0)
        return int(v) if v is not None else None
    except Exception:
        return None


def _contract_tricks(state: GameState) -> int:
    """The contract size in tricks. Pedro/Preferans store an int (deal.bid /
    deal.contractBid); Contract Bridge stores a string contract ("1S",
    "3NT") whose leading digits are the level."""
    for addr in (("deal", "contractBid"), ("deal", "bid")):
        try:
            table = state.vars[addr[0]].get(addr[1], {})
            v = table.get(0)
            if isinstance(v, int) and v > 0:
                return v
        except Exception:
            continue
    try:
        v = state.vars["deal"].get("contract", {}).get(0)
        if isinstance(v, str) and v:
            digits = ""
            for ch in v:
                if ch.isdigit():
                    digits += ch
                else:
                    break
            if digits:
                # A bridge-style contract string ("1S", "7NT"): the level is
                # bid ONE OVER BOOK, so level 1 means 6+1 = 7 tricks.
                return 6 + int(digits)
    except Exception:
        pass
    return 0


def _solo_bid(state: GameState, seat: int) -> int | None:
    """Oh Hell's per-seat bid (deal.bid[seat]), or None when unset."""
    try:
        table = state.vars["seat"].get("bid", {})
        v = table.get(seat)
        return int(v) if isinstance(v, int) else None
    except Exception:
        return None


def _seat_tricks_won(state: GameState, seat: int) -> int:
    """Tricks the seat's side has won this deal, from the engine's own
    per-team counter (mech["tricks_won"], keyed by team = seat % 2 for a
    teams:none ruleset). This is what the score phase reads via
    tricksWon(p), so the policy and the scorer agree."""
    try:
        tw = state.mech.get("tricks_won", {})
        return int(tw.get(seat % 2, 0))
    except Exception:
        return 0


def _needs_tricks(state: GameState, seat: int) -> bool:
    """True when the seat's side still needs tricks to make its contract.
    Declarer side: needs the contract size in tricks. Defender side: needs
    to set it (any trick beyond the contract). For a solo game (Oh Hell) the
    seat needs its own bid in tricks — and once it has the bid, it must NOT
    win more (bid-exactness scores the wrong count as a miss)."""
    dec = _contract_seat(state)
    need = _contract_tricks(state)
    solo_bid = _solo_bid(state, seat)
    won = _seat_tricks_won(state, seat)
    if solo_bid is not None:
        # Oh Hell: the seat needs exactly its bid; past it, play to lose.
        return won < solo_bid
    if need <= 0:
        return False
    if dec is None:
        return True  # no declarer known: play to win tricks
    same_side = seat == dec or (seat % 2) == (dec % 2)
    if same_side:
        return won < need
    return True  # defenders always try to set


def heuristic_play(state: GameState, legal: list[dict[str, Any]]) -> dict[str, Any] | None:
    """Pick a card-play move with the heuristic policy (M24), or None when
    the legal moves are not card plays (the caller falls back).

    The declarer's side plays to make its contract and the defenders to set
    it: when the seat's side still needs tricks, it plays the lowest card
    that wins the trick so far; otherwise the lowest card it holds. It only
    ever picks from the ruleset's legal moves, and it is a pure function of
    the visible state (no rng), so a replayed log reproduces the game.
    """
    plays = [m for m in legal if m.get("play") and not m.get("call")]
    if not plays:
        return None
    seat = int(plays[0].get("seat", 0))
    # A controlled (dummy) move carries `dummy` = the exposed seat whose hand
    # is being played; the contract check must read THAT seat's side, not the
    # controller's (Preferans play-in-the-light: the whister plays the
    # defenders' hands, and the declarer's own hand is one of them).
    controlled = plays[0].get("dummy")
    contract_seat = int(controlled) if controlled is not None else seat
    params: dict[str, Any] = {}
    try:
        from .engine import _current_phase

        params = _current_phase(state).get("params", {}) or {}
    except Exception:
        params = {}
    trick = list(state.trick)
    if not trick:
        # Leading: play the lowest card of the lowest-strength suit (set a
        # suit up rather than burn a winner).
        def strength(c: str) -> int:
            return _strength_of_card(state, c, params)

        return min(plays, key=lambda m: (strength(str(m["play"])), str(m["play"])))
    # Following: the lowest card that wins the trick so far, else the lowest.
    winner = _current_trick_winner(state, params)
    if winner is not None and winner != contract_seat and _needs_tricks(state, contract_seat):
        # Try to win the trick with the lowest winning card. A card wins the
        # trick if, under the ruleset's own winner rule, it would beat every
        # card played so far: a trump beats a non-trump (and a higher trump
        # beats a lower one); otherwise a higher card of the led suit wins.
        led = _suit_of(state, trick[0][1], params, None)
        trump = str(params.get("trump", "none") or "none")

        def eff(card: str) -> str:
            return _suit_of(state, card, params, None)

        def strength2(card: str) -> int:
            return _strength_of_card(state, card, params)

        def is_trump(card: str) -> bool:
            return trump != "none" and eff(card) == trump

        def beats(candidate: str, other: str) -> bool:
            """True when `candidate` would beat `other` in the trick."""
            if is_trump(candidate):
                return not is_trump(other) or strength2(candidate) > strength2(other)
            if eff(candidate) == led and eff(other) == led:
                return strength2(candidate) > strength2(other)
            return False

        def wins(m: dict[str, Any]) -> bool:
            c = str(m["play"])
            # The candidate must beat every card already in the trick.
            return all(beats(c, tc) for _, tc in trick)

        winners = [m for m in plays if wins(m)]
        if winners:
            return min(
                winners,
                key=lambda m: (strength2(str(m["play"])), str(m["play"])),
            )

    # Otherwise (or no winning card): the lowest card held.
    def strength_low(c: str) -> int:
        return _strength_of_card(state, c, params)

    return min(plays, key=lambda m: (strength_low(str(m["play"])), str(m["play"])))
