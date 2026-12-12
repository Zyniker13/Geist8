# 0044 — French Tarot is blocked: special trumps and the Fool, two-phase play, and a contract/bout/Excuse scoring system

- **Date:** 2026-12-02
- **Status:** accepted (blocker recorded; French Tarot moved to Needs the Maintainer)

## Context

French Tarot (catalogue: `docs/CATALOGUE.md`, Wave 3 first tranche) is a **tarot point-trick** game on a **Tarot 78** deck (22 trumps — the Fool plus trumps 1–21 — and 56 ordinary cards in four suits of 14), played by **3–5** players (four-player first), source Pagat and the FFT official rules. The catalogue note: "Four-player first; FFT contracts, bouts, Excuse, petit au bout, handfuls."

Several features make it distinct from any expressible base:

1. **Special trumps and the Fool.** The 22 trumps are not ordinary rank+suit cards: the **Fool** (le Fou) is a special card that can be played at any time, is never taken by a trick, and is scored separately; the **21 trumps** each have a fixed point value (the four "honours" — the 1, 2, 3, and 4 of trumps — and the **Petit** (trump 1) and **Bout** (trump 21) are special). The DSL's card model is rank+suit only (`CARD_ID_RE` = `^((?:10|[A23456789JQK]))([CDHS])$`); it has no notion of a 22-card trump suit, a Fool that is never taken, or per-card trump point values. This is the same class of blocker as **Königrufen / Dreiertarock** (22 trumps + the Sküs) and the special cards in other tarot games.
2. **Two-phase play.** In each trick a player first plays a card to the table, then **may** play a second card from their hand to the table (a "handful"); the trick winner collects **all** the cards on the table. The DSL's trick model is one-card-per-player-per-trick; it has no second-phase optional play and no "collect the whole table" trick resolution.
3. **Contracts and the Excuse.** The declarer names a **contract** (a suit to take, a number of trumps, or a number of points) and must fulfill it; if they fail, the **Excuse** (a player who holds the Petit and Bout and plays them in the first trick) can shift the penalty. This is a declarer post-bid declaration with a conditional penalty-shift, not expressible (cf. the declarer post-bid card/suit choice blocker, 0004, and the out-of-turn auction calls blocker, 0006).
4. **Bouts and complex scoring.** A **bout** is a sequence of hands in which the same declarer continues until they fail a contract; scoring involves points, trumps, honours, the Petit/Bout, canasta-style bonuses, and the Excuse penalty. This is a multi-hand session with a complex, non-monotonic scoring total (cf. the non-monotonic-total blocker, 0026, and the three-part-session blocker, 0037).

## Decision

Record **French Tarot** as **blocked** under Needs the Maintainer. Its defining features — **special trumps and the Fool**, **two-phase play with table collection**, **contracts with the Excuse penalty-shift**, and **bouts with complex scoring** — are not expressible in the current DSL. Do not commit a partial ruleset that drops any of these.

This combines the special-trumps/Fool blocker (the tarot class), the two-phase-play blocker, the declarer-contract/Excuse blocker (0004/0006), and the multi-hand bout / complex-scoring blocker (0026/0037).

## Consequences

- The French Tarot catalogue entry stays open until the DSL supports **a 22-card trump suit with a Fool that is never taken and per-card trump point values**, **two-phase play with table collection**, **contracts with the Excuse penalty-shift**, and **bouts with complex scoring**.
- No expressible base exists; French Tarot is not a reskin of any existing ruleset.
