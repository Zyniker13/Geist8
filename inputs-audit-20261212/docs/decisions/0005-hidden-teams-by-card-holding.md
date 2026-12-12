# 0005 — Sheepshead and Doppelkopf are blocked: teams are seat-based, not card-based

- **Date:** 2026-12-01
- **Status:** accepted (blocker recorded; both games moved to Needs the Maintainer)

## Context

Sheepshead (Wave 3) and Doppelkopf (Wave 3) are both "Point Trick / Hidden Teams" games. Their defining feature is a **partnership determined by which cards a player holds**, not by seat:

- **Doppelkopf:** the two players holding the queens of clubs are partners against the other two. The partnership is hidden until the queens are played. (DDV standard; the catalogue entry is defined by this hidden card-based partnership.)
- **Sheepshead:** the picker's partner is the holder of a designated card — the jack of diamonds, or a called ace of a fail suit. The partnership is hidden until that card is played.

The DSL's team model is **seat-based**. `players.teams` is a static string (`none` or `partnershipOpposite`), and the `team(seat)` / `partner(seat)` functions derive a seat's team from that static spec. `holderOf(card)` returns the *seat* that holds a card (used by Skat, Belote, Hearts to attribute points), but there is no way to **define** a team by card holding: no `teamByCard`, no team-assignment mechanic, and no phase that sets a per-seat team from the dealt hands. The checker's `SCOPE_FOR_PREFIX` and the schema's `playersSpec` confirm teams come only from the static `teams` string.

A first draft of Doppelkopf that declared a `deal.partner` per seat and used `team(holderOf('QC'))` in scoring would be internally inconsistent: `team()` is seat-derived from the static spec, so it cannot return a team that depends on which seats hold the queens. The draft would fault at runtime and was not committed.

## Decision

Record **Sheepshead** and **Doppelkopf** as **blocked** under Needs the Maintainer, in a new class: a game whose teams are defined by card holding (dynamic, hidden) cannot be expressed because the team model is seat-based. Do not commit a partial ruleset that mis-represents the partnership.

This is distinct from decision 0004 (Bavarian Schafkopf): 0004 is blocked on a *declarer post-bid card/suit choice* mechanic; 0005 is blocked on *card-based team definition* itself. Both Sheepshead and Doppelkopf would additionally need the 0004-style choice for their bidding/announcement flows (Doppelkopf's Hochzeit/Armut/Solo, Sheepshead's picker + called-ace), but the card-based partnership is the first and independent blocker.

## Consequences

- The Sheepshead and Doppelkopf catalogue entries stay open until the team model supports card-based (dynamic, hidden) partnerships — e.g. a `teamByCard`/team-assignment mechanic that sets a per-seat team from the dealt hands, resolvable by `team(seat)`.
- Doppelkopf's 40-card option and its announcements/wedding/solos are secondary; the hidden card-based partnership is the core and is the blocker.
- Sheepshead's 3/4/5-player picker flow and the called-ace / jack-of-diamonds partner are both card-based and blocked the same way.
- Other "Hidden Teams" entries (Bavarian Schafkopf) are blocked on 0004; once card-based teams exist, re-check them for any residual 0004-style choice needs.
