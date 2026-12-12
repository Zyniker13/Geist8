# 0007 — Klaverjassen is blocked: roem needs trick-level combination detection

- **Date:** 2026-12-01
- **Status:** accepted (blocker recorded; Klaverjassen moved to Needs the Maintainer)

## Context

Klaverjassen (Amsterdam version) is a four-player partnership point-trick game on the Piquet 32. The catalogue entry names its defining features: "Amsterdam/Rotterdam trump obligations and **roem**." Roem is the bonus-point system: the team that wins a trick claims bonus points for the card combinations contained in that trick — a run of three of a suit (20), a run of four (50), a run of three or four including the king and queen of trump (40 / 70), four kings/queens/aces/tens (100), four jacks (200), and the king and queen of trump (stuk, 20), plus 10 for the last trick and 100 for taking all tricks (pit). The runs use the roem order ace, king, queen, jack, ten, nine, eight, seven, which is different from both the trick-taking rank and the natural rank.

The DSL's trick model offers exactly two trick-level operations: `trick.sum(c, f)` (an aggregate over the trick's cards) and `trick.winner`. There is no predicate that inspects the *set* of cards in a trick for a pattern — "these cards form a run of three in a suit," "these cards are four of a kind," "these cards include the king and queen of trump." The `run` concept that exists in the DSL belongs to melding games (a run is a sequence in a player's *hand*, e.g. rummy, pinochle melds); it is not a trick-level combination detector and cannot be pointed at the cards of a won trick.

Roem is scored on the trick that is won, so it is inherently trick-level: the combination is determined by which cards ended up in the trick, a function of play, not a pre-declared meld. `trick.sum` can add up card values but cannot detect a run or a four-of-a-kind among the trick's cards. A first draft that dropped roem would be a plain Belote-like point game with a different trump choice and trump rank — not the catalogue-defined Klaverjassen. Per the decision 0004/0005/0006 precedent, a partial that omits the catalogue-defining feature is not "done."

## Decision

Record **Klaverjassen** as **blocked** under Needs the Maintainer, in a new class: a game whose scoring depends on **trick-level combination detection** (roem — runs and four-of-a-kind within a won trick) cannot be expressed because the trick model only supports `trick.sum` (aggregate) and `trick.winner`, with no set-pattern predicate over a trick's cards.

This is distinct from the earlier blockers: 0004 (declarer post-bid card/suit choice), 0005 (card-based team definition), 0006 (out-of-turn auction calls). 0007 is about **scoring** — detecting a pattern in the set of cards of a trick — not about the auction or the team model. Klaverjassen's trump choice (a suit auction with a compulsory all-pass) and its non-natural trump rank (jack, nine, ace, ten, king, queen, eight, seven) *are* expressible via `auction.ladder` and a `strength(c)` def (as Skat does for jacks-as-trump); the roem is the first and independent blocker.

## Consequences

- The Klaverjassen catalogue entry stays open until the trick model supports set-pattern detection over a trick's cards (e.g. a `trick.hasRun(suit, length)` / `trick.hasFourOfKind()` style predicate, or a general "trick contains combination X" test) so that roem can be claimed by the winning team.
- The Kraken / Wilde Boom variation (hand-claimed roem, kraak doubling) is a different profile and is not the catalogue entry; it would additionally need hand-level roem claims and the kraak doubling.
- Other games that score bonus points for combinations within a trick (if any appear in later waves) are blocked the same way.
