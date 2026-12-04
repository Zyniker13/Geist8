# 0001 — Jokers and wild cards

**Status:** proposal for M4. Unblocks decisions 0021, 0028, 0029, 0030, 0042,
0043 (Five Hundred, Hand and Foot, Contract Rummy, Kalooki, Bid Whist,
Canasta) — the six catalogue records blocked on one class: cards the
rank+suit model cannot hold.

## Problem

The card model is `rank + suit` (id `QS`, rank `Q`, suit `S`). The deck
model is `base / copies / remove / add / faces`, and `add` entries are
validated as rank+suit ids. Six games need cards outside that space:

- **Jokers as distinct cards.** Bid Whist adds two jokers ranked above the
  aces (big over little). Five Hundred adds one joker that is the highest
  trump, or the highest card of a nominated suit in no-trump contracts.
  Hand and Foot, Contract Rummy, Kalooki and Canasta add jokers that are
  wild: they substitute for any missing card in a set or a run.
- **Ordinary cards with wild roles.** Canasta's red threes (3♥/3♦) may be
  played only onto a meld and count as jokers for completing a canasta —
  a normal rank+suit id whose *role* depends on context.

Every mechanic these games otherwise need (two-deck deals, the
draw-or-discard turn, sets and runs, conditional discard piles, meld and
penalty scoring) is already expressible; the records isolate the joker /
wild-card blocker as the only decisive one (0021 §blocker, 0028, 0029,
0030, 0042 §1, 0043 §1).

## The smallest change

Two new properties on `deckSpec`, nothing else in the schema:

```jsonc
"deck": {
  "base": "french-52",
  "copies": 2,
  "jokers": 4,                 // distinct joker cards, ids Joker1..JokerN
  "wilds": ["3H", "3D"]        // ordinary ids that act as wilds in melds
}
```

1. **`deck.jokers: N`** materialises N joker cards with ids `Joker1` …
   `JokerN`. A joker's rank is the literal `Joker`; it has no suit.
   `rankIndex('natural', 'Joker')` orders jokers above the aces, and a
   `strength` def can order several jokers by id (big joker = higher id).
   Because jokers enter through a count rather than `deck.add`, the
   add/remove lists stay pure rank+suit ids and no id grammar changes.
2. **`deck.wilds`** names ordinary card ids that act as wilds when a meld
   is formed (Canasta's red threes). Jokers are wild in melds by default.
3. **`melding.turn` params gain `wildsWorth`**: the point value a wild
   card counts for when melded (Hand and Foot: 50). Default is the value
   of the card the wild stands for (Kalooki: "the joker takes on the point
   value of the card it represents").

### Engine notes

- The rank/suit helpers (`context._rank`, `meld._rank`, `melding._rank`,
  the expression `.rank`/`.suit` members) check the `Joker` prefix before
  slicing: `Joker3`.rank == `Joker`, `.suit` == `""`, `.id` == `Joker3`.
- Trick play needs no new machinery: effective suit and strength already
  come from `suitOf`/`strength` defs (the euchre left-bower pattern), so a
  joker is "the highest trump" as soon as a strength def says so.
- Meld play: `all_melds`/`best_melds` try each wild as a substitute for
  any missing card of a set or run; a wild counts as `wildsWorth` points
  or as the card it stands for.

### The checker delta

The snapshot checker (inputs/scripts/consistency.py) hardcodes two things
the schema does not: the card-id regex and the deck-size formula. The
card-id regex needs no change (jokers are quoted as `JokerN`, which never
matches the rank+suit scan). The deck-size formula must count jokers:

```python
size += int(deck.get("jokers", 0))   # next to size += len(deck.get("add", []))
```

That is the entire upstream checker change. Until the snapshot is updated,
`scripts/check_proposed.py` runs the snapshot checker's own code with
`SCHEMA_PATH` pointed at `schema/proposed/0001-…schema.json` and this one
deck-size delta applied at runtime; it edits nothing under `inputs/`.

## Scope and what stays out

- **Unblocked by this mechanic alone:** Canasta, Hand and Foot, Contract
  Rummy, Kalooki — their rulesets land under `proposed-rulesets/0001/`.
- **Partially unblocked:** Five Hundred and Bid Whist need jokers as
  distinct trick cards (covered here), but Five Hundred also needs the
  contractor to nominate the Joker's suit at the start of play and Bid
  Whist also needs a dealer-set kitty awarded by the first trick plus a
  post-bid suit/direction declaration (0042 §2–3). Those are declarer
  choice / exchange mechanics — separate proposals, listed in the order
  M6 and the auction milestones already set. No half-expressible rulesets
  for them are committed here.
- **Named profiles** (Canasta Modern American, Kalooki national
  profiles) stay deferred to their variants milestone (decision 0002).

## Alternatives considered

- **Add joker ids to `deck.add` and widen the id regex** (`^J[0-9]+$` or
  a `Jk` suit). Rejected: it redefines the id grammar that every tool
  slices by rank/suit; `J1` parses as the jack of some suit, and the
  checker's regex is in code, not schema, so the change silently leaks
  beyond the schema file. A count keeps the existing 52-id space intact.
- **Model wildness as a per-card `wild` flag inside the deck spec**
  (`add: [{"id": "3H", "wild": true}]`). Rejected: it changes the shape
  of `add` from strings to objects for every ruleset and duplicates what
  a list already says.
- **Nominate the Joker's suit through a match var set by a def.** Works,
  but the *who and when* of setting it is an auction/post-bid choice —
  the same class as M6 — so it stays out of the smallest change.
- **Defer everything until Tarot's 22-trump deck (0015/0044).** Rejected:
  the rummy quartet is unblocked by this mechanic alone, and waiting
  couples two independent changes.
