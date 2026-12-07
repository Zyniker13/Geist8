# 0038 — Pagat per-game pages unavailable; profiles follow proposal text

## Context

M13 asks for each patience profile's sources to be named by link in `docs/notes/<id>.md`. Proposal 0038 names Pagat per-game pages as the primary source for all ten games (pyramid.html, golf.html, canfield.html, yukon.html, fortythieves.html, accordion.html, bakersdozen.html, gaps.html, lucie.html, aces.html).

## Decision

All ten Pagat per-game pages return HTTP 404 (verified 2026-12-07); the index at https://www.pagat.com/solitaire/ returns HTTP 200 but carries no per-game links. Follow the proposal's profile table as the source of truth — the profiles are chosen standard forms, not a research record — and name the Pagat URLs in `docs/notes/0038-patience-profiles.md` as links without claiming they resolve. Common variants are recorded as left out. This is recorded for Mahler's review, not as an approval.

## Consequences

- Each game doc names sources as links that do not resolve today; if Pagat is back, the links can be re-verified.
- The build proceeds one game at a time. Games whose mechanics are not expressible in the base DSL will be recorded as blocked with the reason, and the rest go on.

## Yukon (blocked, 2026-12-07)

Standard Yukon is king-to-ace in a single suit-agnostic foundation, dealt
all-face-up with no stock/waste. The `solitaire.turn` base mechanism hardcodes
a per-suit ace-up foundation (`_foundation_ok`) and a stock/waste draw loop.
There is no supported foundation-behavior flag in `solitaire.turn` that would
make one shared foundation suit-agnostic. Same class of block as Canfield /
Pyramid / Aces Up: would need a generic foundation-mode in the interpreter, not
a ruleset clone.

## Gaps / Montana and La Belle Lucie (blocked, 2026-12-07)

Both are the same class as Yukon / Canfield / Pyramid / Aces Up: a single
suit-agnostic foundation pile (ace-to-king, all cards in one pile) and a
deal shape the base DSL does not express. `solitaire.turn`'s `_foundation_ok`
hardcodes a per-suit ace-up foundation; there is no supported
foundation-mode flag in the interpreter. Building either game would need a
generic foundation-mode, not just a ruleset.
