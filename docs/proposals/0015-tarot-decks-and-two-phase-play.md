# 0015 — Tarot decks and two-phase play

**Status:** proposal for M9. Unblocks decisions 0015 and 0044 (Königrufen,
Dreiertarock, French Tarot) — the catalogue records whose first and
independent blocker is the **22-trump deck** (plus, for French Tarot,
two-phase play, the Fool, and the bout/Excuse scoring system).

## Problem

The card model in the DSL is rank+suit: `CARD_ID_RE = ^((?:10|[A23456789JQK]))([CDHS])$`.
The deck model is `base / copies / remove / add / faces`, where `add` entries
are rank+suit ids. Neither tarot deck fits:

- **Königrufen / Dreiertarock (decision 0015):** a 54-card pack of 56 ordinary
  cards (8 each of Clubs/Spades/Hearts/Diamonds) plus **22 numbered trumps** —
  the Sküs (Joker-like highest trump), the Mond (XXII) and the Pagat (I) —
  plus the Sküs as the highest trump. There is no card id for these 22 trumps
  or the Sküs.
- **French Tarot (decision 0044):** a 78-card pack — the Fool (a special card
  that can be played at any time, is never taken by a trick, and is scored
  separately), 21 numbered trumps each with a fixed point value (honours,
  Petit, Bout), and 56 ordinary cards in four suits of 14. In addition,
  each trick has a **two-phase** structure: a player first plays a card to
  the table, then *may* play a second card (a "handful"); the trick winner
  collects **all** the cards on the table. The DSL's trick model is one card
  per player per trick and one-card-collection per trick.

Both are the same class of blocker (special trumps / the Fool), and French
Tarot adds a second mechanic (two-phase play) and a third
(contracts with the Excuse penalty-shift) and a fourth (bouts with
complex scoring).

## The smallest change (deck extension shipped; rest proposed, not shipped)

1. **A trump deck**: `deck.base: "tarot"` (or a `trumps` count on `deckSpec`,
   reusing the jokers mechanism from proposal 0001) so the 22 trumps are
   members of a fixed set of cards with ids `Trump1` … `Trump21`
   (or `Tarock1` …) and a `Fool`. Slide the same shape in as
   `deck.add` with ids like `T1H` is not sufficient — the DSL has no trump
   suit, and the existing rank+suit model cannot hold a Fool. The smallest
   real change is a new `deck.trumps` block with a `values` map and a
   `Fool` id.
2. **Two-phase trick play**: a `trick.phase2` block in which a player may
   play a second card after the first round; trick resolution collects the
   whole table. Needs an engine change in trick-play and phase gating —
   the trick model and the effect pipeline are per-card and per-turn.
3. **Contracts and the Excuse**: a declarer post-bid declaration with a
   conditional penalty-shift (same class as proposal 0004's declarer
   choices, plus a `shiftPenalty` effect — not shipped here).
4. **Bouts**: a multi-hand session with a non-monotonic score
   (same class as decision 0026 / 0037 — out of scope for M9).

## Status

**Deck extension shipped (M9, 2026-12-06):** `deck.trumps` and `deck.fool`
(proposed schema `schema/proposed/0015-tarot-decks-and-two-phase-play.schema.json`), trump/Fool card ids in the deck, effective suit "trump" and natural strength in the trick path, deck-size check counts trumps/Fool.

**Not shipped (blocked):** two-phase trick play, Excuse penalty-shift and bouts — the catalogue records for Königrufen, Dreiertarock and French Tarot remain blocked on those mechanics. No rulesets landed.

## Alternatives considered

- **Model trumps as a new suit** (e.g. `T1` through `T21` with suit `T`).
  Rejected: the 22 trumps do not belong to a rank+suit ordering; the Fool
  is not a card at all in the current model, and a trump suit would still
  not express per-trump point values, the Pagat/Mond/Sküs specialties, or
  the Fool-never-taken rule.
- **Model the Fool as a Joker** (proposal 0001). Rejected: the Fool is a
  distinct card with distinct rules (played at any time, never taken,
  scored separately) — jokers are never named or taken either, but every
  joker is a trump-like wild, not a point-scored special.
- **Defer to M10 and M11**: rejected — the blocker is the same tarot
  deck for all three games; the record is recorded now, the games stay
  blocked until a tarot deck exists.

## What is and is not unblocked

- Unblocked: the trump deck itself — a ruleset can declare `deck.base: "tarot"` (or `trumps` count) and the interpreter materialises `Trump1..TrumpN` / `Fool` with effective suit "trump" and natural strength; the deck-size check counts them.
- Not unblocked: two-phase trick play, the Excuse penalty-shift, and bouts — no rulesets landed yet. Königrufen, Dreiertarock and French Tarot stay blocked on those mechanics.
