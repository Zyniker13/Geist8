# 0042 — The tarot Cavalier's rank token is `N`, and the tarot strength path honors a declared order

## Context

French Tarot's ordinary suits have 14 ranks (1, 2..10, J, Cavalier, Q, K), but the
engine's card model is rank+suit with `CARD_ID_RE = ^((?:10|[A23456789JQK]))([CDHS])$`
and the canonical rank ladder `A,2..10,J,Q,K` (13 ranks). The Cavalier had no
expressible token: its natural initial "C" collides with the clubs suit letter, and
neither the canonical ladder nor `CARD_ID_RE` holds a 14th rank. Decision 0015 had
recorded the tarot deck as a blocker needing the maintainer's nod on the rank token.

The maintainer decided (2026-12-10, Mahler): the tarot Cavalier's rank token is `N`
(for kNight). The tarot-56 ordinary ladder is `1, 2..10, J, N, Q, K` (the pip `1` is
the tarot ace, written `A`), `CARD_ID_RE` accepts `N` as a rank, and the strength path
honors the tarot ladder the way `climbing._rank_higher` reads a declared order.

## Decision

- **`tarot-56` base deck** (`parlorlab/state.py`): 14 ranks `["1","2","3","4","5","6","7","8","9","10","J","N","Q","K"]`
  x 4 suits = 56 ordinary cards. The Cavalier's token is `N`; the pip `1` is the tarot
  ace. With `deck.trumps: 21` and `deck.fool` it forms the 78-card French Tarot pack.
- **`CARD_ID_RE`** (`scripts/check_proposed.py`, on the Geist8 side; `inputs/` is never
  edited): accepts `N` (tarot Cavalier) and `NB` (tarock Knight) as rank tokens, keeping
  `A` so existing rulesets that reference aces still validate.
- **Strength path**: the tarot ruleset declares its ladder in `orders.natural` and its
  `strength` def compares `c.rank` explicitly (trumps `T1..T21`/`T1..T22` above the
  ordinary ranks). The DSL's `c.suit` returns the effective suit `"trump"` for Trump/Fool
  cards (`parlorlab/expr.py`), so a def compares `c.suit == 'trump'` without string methods.
  This honors the tarot ladder the way `climbing._rank_higher` reads a declared order: the
  ruleset's own `orders.natural` is authoritative for its game.
- **`tarock-54` base deck** (Königrufen / Dreiertarock, decision 0015): 32 suit cards with
  asymmetric ordinary ranks by suit colour (black `K,Q,NB,J,10,9,8,7`, red `K,Q,NB,J,1,2,3,4`)
  + 22 trumps (`Trump1..22`, `Trump22` = the Skues). `deck_cards` special-cases the
  per-colour branch; the 22 trumps come from `deck.trumps`; there is no Fool.

## Consequences

- French Tarot (`proposed-rulesets/0015/french-tarot.ruleset.json`) and Königrufen
  (`proposed-rulesets/0015/koenigrufen.ruleset.json`) ship on these decks and play full
  games without error; check.sh green.
- The Cavalier blocker no longer needs the maintainer. Dreiertarock (the third M14 game,
  on the tarock-54 deck) is the remaining tarot game.
- The tarot-56 ladder's pip `1` is written `A` (the tarot ace); the card id stays `1C`
  etc. (rank `1`), so no display change is needed in the card model.