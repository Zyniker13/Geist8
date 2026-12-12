# 0003 — Card-id validation handles the two-character "10" rank

## Context

The consistency checker validates card ids against `CARD_ID_RE`, which was
`^([A2345678910JQK])([CDHS])$` — a single rank character plus a suit. But the
built-in `french-52` base deck defines the rank `"10"` (two characters), so its
card ids are three characters long (`10C`, `10D`, …). `deck_cards()` correctly
builds those ids, but `CARD_ID_RE` rejected them. Any ruleset that removed the
10s — e.g. the Italian 40-card deck used by Briscola (French 52 minus the 8s,
9s and 10s) — failed with `deck.remove entry '10C' is not a card id`, even
though `10C` is a valid card in the base deck.

## Decision

Make the rank part of the card-id pattern match either the two-character `10`
or a single character: `^((?:10|[A23456789JQK]))([CDHS])$`. The same fix is
applied to the expression-scan regex that finds quoted card ids in rule text and
defs, so a `10C` referenced in an expression is also recognised.

## Consequences

- Decks that remove or add 10s now validate correctly; Briscola's Italian 40
  deck passes.
- No existing ruleset referenced a 10-card, so no previously-valid file changes
  status. The change only widens what is accepted.
- The pattern is anchored and non-backtracking, so there is no performance or
  ambiguity concern.
