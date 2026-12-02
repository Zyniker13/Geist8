# 0010 — Escoba is blocked: the complement-to-15 capture is a fixed-target match the DSL's capture modes don't evidence

- **Date:** 2026-12-01
- **Status:** accepted (blocker recorded; Escoba moved to Needs the Maintainer)

## Context

Escoba (Escoba de Quince) is a fishing/capture game played with the **Spanish 40** (four suits of 1–7 plus Sota/Jack, Caballo/Horse and Rey/King; capture values 1–7 face value, Sota 8, Caballo 9, Rey 10). Three cards are dealt to each player and four face up on the table; the rest is the stock. A turn plays one card to the table, which may capture a set of table cards. Sweeps (escobas) and the four fixed points (most cards, most coins, the seven of coins, the setenta/prime) are scored, and the first side to 21 wins.

The catalogue entry (CATALOGUE.md:58) names the game by its **capture rule**: "Captures total 15; sweeps." That rule is the defining feature:

> The card played captures any one set of cards which, **together with the played card, add up to 15.**

So a played card of value *v* captures a set of table cards whose values sum to **15 − v** — a **complement to a fixed target (15)**, not a set that sums to the played card's own value.

The only fishing/capture ruleset in the repo is Scopa, whose capture is a different predicate: a played card captures a face-up card of **equal value**, or a set of two or more face-up cards whose values **sum to the played card's value** (`capture.match: "singleOrSetSum"`). Escoba's complement-to-15 is not that predicate. The schema leaves `capture.match` free-form (it does not enumerate the match modes the engine accepts), and the authoritative Swift `rules-cli` validator is not in this repository, so there is no evidence in the repo that a fixed-target complement match mode exists, and none can be confirmed here.

A first draft that dropped the complement-to-15 capture (e.g. reusing Scopa's `singleOrSetSum`) would be a reskinned Scopa on the Spanish 40 — not the catalogue-defined game. Per the decision 0004/0005/0006/0007/0008/0009 precedent, a partial that omits the catalogue-defining feature is not "done."

## Decision

Record **Escoba** as **blocked** under Needs the Maintainer, in a new class: a game whose defining feature is a **fixed-target complement capture** (the played card plus the captured set must total a constant, 15) cannot be expressed with the capture match modes evidenced in the repo (`singleOrSetSum`), and the authoritative validator is unavailable to confirm a fixed-target complement mode. Do not commit a partial ruleset that reuses Scopa's equal-value / sum-to-played-card capture.

This is distinct from the other blockers: 0004 (declarer post-bid card/suit choice), 0005 (card-based team definition), 0006 (out-of-turn auction calls), 0007 (trick-level combination detection), 0008 (two-seat auction negotiation), 0009 (mid-trick, out-of-turn, conditional actions). 0010 is about a **capture match predicate** — a fixed-target complement rather than a sum-to-played-card.

## Consequences

- The Escoba catalogue entry stays open until the DSL's capture mechanic supports a **fixed-target complement match** (a played card captures the set of table cards whose values sum to a constant minus the played card's value), or the authoritative validator confirms such a mode exists.
- Other fishing/capture games whose defining capture is a fixed-target complement (if any appear in later waves) are blocked the same way.
- Escoba's Spanish 40 deck (french-52 minus 8/9/10, the same base as Scopa/Briscola), the capture values (1–7 face, Sota 8, Caballo 9, Rey 10), the staggered deal, the sweeps, the four fixed points and the 21-point target **are** expressible via the Scopa template; the complement-to-15 capture is the first and independent blocker.
