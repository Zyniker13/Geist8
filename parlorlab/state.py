"""Core values: cards, seats, zones, immutable game state."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Any

# A card is its id string, e.g. "2C", "10H", "QS". Ranks: A 2-9 10 J Q K (or
# others as the deck defines); suits: single letters (C D H S, ...).
Card = str
# A seat is its index as a string name; we use ints internally but seats are
# referenced in expressions by position ("seat"). Seat identity = int index.
Seat = int
# Teams are ints; "none" games use one team per seat (seat i -> team i).
Team = int

BASE_DECKS: dict[str, tuple[list[str], list[str]]] = {
    "french-52": (
        ["A", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K"],
        ["C", "D", "H", "S"],
    ),
    "euchre-24": (["9", "10", "J", "Q", "K", "A"], ["C", "D", "H", "S"]),
    # Tarot ordinary suit (proposal 0015): 14 ranks x 4 suits = 56 cards. The
    # Cavalier's token is "N" (for kNight, per the 2026-12-10 maintainer
    # decision); the pip "1" is the tarot ace. Tarot games add the numbered
    # trumps and the Fool via deck.trumps / deck.fool.
    "tarot-56": (
        ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "N", "Q", "K"],
        ["C", "D", "H", "S"],
    ),
    # Austrian Tarock 54 (proposal 0015 / decision 0015): 32 suit cards + 22
    # trumps. The ordinary ranks are ASYMMETRIC by suit colour — black suits
    # (C, S) rank K, Q, NB, J, 10, 9, 8, 7 and red suits (D, H) rank K, Q, NB,
    # J, 1, 2, 3, 4 — so deck_cards special-cases this base with a per-colour
    # branch (the uniform ranks x suits tuple below does not apply). The 22
    # trumps (Trump1..22, Trump22 = the Skues, the Joker-like highest) are added
    # via deck.trumps; there is no Fool. NB is the Knight (a court between J
    # and Q on the tarot ladder).
    "tarock-54": (
        ["K", "Q", "NB", "J", "10", "9", "8", "7"],
        ["C", "S", "D", "H"],
    ),
}


# tarock-54 ordinary ranks by suit colour: black suits (C, S) and red (D, H)
# share the top four (K, Q, NB, J) but differ below it.
_TAROCK_BLACK = ["K", "Q", "NB", "J", "10", "9", "8", "7"]
_TAROCK_RED = ["K", "Q", "NB", "J", "1", "2", "3", "4"]


def deck_cards(deck: Mapping[str, Any]) -> list[Card]:
    """Materialise a deck spec into an ordered card list.

    Order: for each copy, base-deck order (suits inner), minus removed cards,
    plus added cards at the end. Shuffling happens later, from the seeded RNG.
    """
    base = deck["base"]
    if base not in BASE_DECKS:
        raise ValueError(f"unknown base deck {base!r}")
    ranks, suits = BASE_DECKS[base]
    copies = int(deck.get("copies", 1))
    removed = set(deck.get("remove", []))
    cards: list[Card] = []
    for _ in range(copies):
        if base == "tarock-54":
            # Asymmetric ordinary ranks by suit colour (see BASE_DECKS): black
            # suits rank K,Q,NB,J,10,9,8,7 and red suits K,Q,NB,J,1,2,3,4.
            for suit in suits:
                colour = _TAROCK_BLACK if suit in ("C", "S") else _TAROCK_RED
                for rank in colour:
                    cid = rank + suit
                    if cid not in removed:
                        cards.append(cid)
            continue
        for suit in suits:
            for rank in ranks:
                cid = rank + suit
                if cid not in removed:
                    cards.append(cid)
    cards.extend(deck.get("add", []))
    # Jokers (proposed deck.jokers, proposal 0001): distinct cards appended
    # after the base copies, ids Joker1..JokerN, rank "Joker", no suit.
    cards.extend(f"Joker{i}" for i in range(1, int(deck.get("jokers", 0)) + 1))
    # Tarot extension (proposal 0015): numbered trumps Trump1..TrumpN appended
    # after the jokers, ids TrumpN, no suit, rank "T<n>"; plus a Fool (rank 0).
    cards.extend(f"Trump{i}" for i in range(1, int(deck.get("trumps", 0)) + 1))
    if deck.get("fool"):
        cards.append("Fool")
    return cards


@dataclass(frozen=True)
class Zone:
    """One zone instance: a list of cards plus per-card faceUp flags."""

    cards: tuple[Card, ...] = ()
    faces: tuple[bool, ...] = ()  # parallel to cards; True = face up

    def add(self, card: Card, face_up: bool = True) -> Zone:
        return Zone(self.cards + (card,), self.faces + (face_up,))

    def add_bottom(self, card: Card, face_up: bool = True) -> Zone:
        return Zone((card,) + self.cards, (face_up,) + self.faces)

    def extend(self, new: tuple[Card, ...], face_up: bool = True) -> Zone:
        return Zone(self.cards + new, self.faces + (face_up,) * len(new))

    def take_top(self, n: int = 1) -> tuple[Zone, tuple[Card, ...]]:
        """Remove the top n cards (the END of the list is the top, like a stack)."""
        if n > len(self.cards):
            raise ValueError(f"zone has {len(self.cards)} cards, cannot take {n}")
        return Zone(self.cards[:-n], self.faces[:-n]), self.cards[-n:]

    def take_bottom(self, n: int = 1) -> tuple[Zone, tuple[Card, ...]]:
        if n > len(self.cards):
            raise ValueError(f"zone has {len(self.cards)} cards, cannot take {n}")
        return Zone(self.cards[n:], self.faces[n:]), self.cards[:n]

    def remove_all(self, cards: tuple[Card, ...]) -> Zone:
        remaining = list(self.cards)
        remaining_faces = list(self.faces)
        for c in cards:
            i = remaining.index(c)  # ValueError if absent — a fault, intentionally
            remaining.pop(i)
            remaining_faces.pop(i)
        return Zone(tuple(remaining), tuple(remaining_faces))

    def clear(self) -> Zone:
        return Zone((), ())

    def with_face(self, card: Card, face_up: bool) -> Zone:
        i = self.cards.index(card)
        return replace(self, faces=self.faces[:i] + (face_up,) + self.faces[i + 1 :])

    def __len__(self) -> int:
        return len(self.cards)


def face_up_all(cards: tuple[Card, ...]) -> tuple[bool, ...]:
    return (True,) * len(cards)


@dataclass(frozen=True)
class Zones:
    """All zones of one game, addressed by (zone_id, owner) where owner is
    None for shared zones and a seat index for seat-scoped zones."""

    ids: tuple[str, ...]
    scopes: dict[str, str]  # zone id -> "shared" | "seat"
    entries: dict[tuple[str, Seat | None], Zone] = field(default_factory=dict)

    def get(self, zone_id: str, owner: Seat | None = None) -> Zone:
        return self.entries.get((zone_id, owner), Zone())

    def put(self, zone_id: str, owner: Seat | None, zone: Zone) -> Zones:
        entries = dict(self.entries)
        entries[(zone_id, owner)] = zone
        return replace(self, entries=entries)

    def cards_of(self, zone_id: str, owner: Seat | None = None) -> tuple[Card, ...]:
        return self.get(zone_id, owner).cards


@dataclass(frozen=True)
class GameState:
    """The whole observable game state. Immutable: every change returns a new
    GameState. `rng_state` carries the seeded random generator's state so a
    replayed log reproduces the same game."""

    ruleset_id: str
    num_seats: int
    num_teams: int
    zones: Zones
    # vars[scope][name][key]: scope in {match, team, deal, seat}; key = team or
    # seat index for scoped vars, 0 for match/deal-level (single instance).
    vars: Mapping[str, Mapping[str, Mapping[Any, Any]]]
    rng_state: tuple[Any, ...]
    # Declared type per var name (from the ruleset), for scalar unboxing.
    var_type: Mapping[str, str] = field(default_factory=dict)
    # Engine bookkeeping for the current phase cycle:
    dealer: Seat = 0
    deal_index: int = 0
    phase_index: int = 0
    trick: tuple[tuple[Seat, Card], ...] = ()
    trick_number: int = 0
    # Game log entries so far (JSON-serialisable dicts).
    log: tuple[dict[str, Any], ...] = ()
    finished: bool = False
    options: Mapping[str, Any] = field(default_factory=dict)
    ruleset: Mapping[str, Any] = field(default_factory=dict)
    # Free-form per-mechanic scratch (e.g. current auction state), immutable.
    mech: Mapping[str, Any] = field(default_factory=dict)
    # var name -> storage scope ("match"/"team"/"deal"/"seat"); the DSL prefix
    # (match./deal./seat./team.) is display sugar, resolved through this map.
    var_scope: Mapping[str, str] = field(default_factory=dict)


def score_of(state: GameState, name: str, seat: Seat) -> Any:
    """Read a seatMatch variable value (the common `match.score[s]` shape)."""
    return state.vars["seat"].get(name, {}).get(seat)


def with_var(state: GameState, scope: str, name: str, key: Any, value: Any) -> GameState:
    table = dict(state.vars[scope].get(name, {}))
    table[key] = value
    vars_ = dict(state.vars)
    vars_[scope] = {**vars_[scope], name: table}
    return replace(state, vars=vars_)
