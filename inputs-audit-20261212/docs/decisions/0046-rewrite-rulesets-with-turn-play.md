# 0046 — Rewrite the 27 rulesets that did not match their games, using a proposed `turn-play` mechanic

- **Date:** 2026-12-12
- **Status:** proposed (waits on the maintainer and on engine support)

## Context

An audit compared every ruleset with the rule page it cites and opened one
Issue per finding. Of the 30 rulesets, 27 differed from their games in ways
that small fixes could not cure: wrong deal sizes, wrong trump or scoring
rules, or a different game under the same name. Many were written with
mechanic names that no example file uses and that are documented nowhere
(`beating.turn`, `capture.play`, `stock.draw` and others), so their meaning
could not be read from this repository at all. The maintainer chose to have
them rewritten instead of marking them blocked.

The four example files show mechanics for trick-taking, auctions, card
exchange and cribbage counting. They show nothing for games played in turns
with draws, discards, melds, captures, attacks or pile moves, which is most of
the 27.

## Decision

- Rewrite all 27 rulesets from their rule pages, each as version `2.0.0`,
  keeping its id, rule-id prefix and place in the catalogue. Rule texts are in
  our own words.
- Trick-taking games use the example mechanics, with a small number of extra
  parameters listed in `docs/mechanics/turn-play.md`.
- Every other game uses one new general mechanic, `turn-play`, in place of a
  separate undocumented mechanic per game. Its contract, and every function
  and name the rewrites use beyond the examples, is written down in
  `docs/mechanics/turn-play.md`.
- The schema is not changed. `turn-play` fits inside the free-form `params`
  object, and the effect forms are the ones the schema already fixes.
- The checker is not changed.
- Each ruleset has a note in `docs/notes/` naming the rule source that was
  read, the variant chosen and everything that is inferred or simplified.
- `durak.transfer` is rewritten to extend `durak.standard` version 2.

## Consequences

- The rulesets now describe the games they are named for, and a reader can
  follow every phase from this repository alone.
- None of them has been run. The Parlor engine is not in this repository, so
  playability is argued from the text, not tested. The engine must implement
  `turn-play` and the listed names before any of these files can load, or the
  files must be adapted to what the engine offers.
- Five helpers (`pinochle.meld`, `belote.declarations`, `gin.deadwood`,
  `gin.deadwoodAgainst`, `cassino.partitions`) move rule content out of the
  ruleset and into the engine. Their required results are stated in the rules
  text.
- Two official rule documents listed as sources, for Belote and for Skat,
  could not be opened and were not compared. The notes say so.
- Belote, which is played anticlockwise in France, is written clockwise, as
  a mirror image.
- Version 2 of a ruleset is not compatible with saved games or overlays made
  for version 1.
