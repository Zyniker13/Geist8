# 0038 — Patience profiles: standard form per game

## Context

Ten patience/solitaire games in the catalogue are blocked on a shared decision: an exact original profile and secondary source must be selected before implementation (decision 0038 in the catalogue). No game can be built until that is pinned down.

## Decision

For each game the proposal selects the most widely documented standard form (English/Pagat standard), as single-player French-52 (or double French for Forty Thieves), with the Pagat per-game page as the primary source. Common variants left out are named per game.

| Game | Profile chosen | Primary source | Common variants left out |
|---|---|---|---|
| Pyramid | 7-row pyramid, 3-card aces build, waste to recycle | https://www.pagat.com/solitaire/pyramid.html | 104-card double-deck; multi-deck variants |
| Golf (Patience) | 7-column tableau, king-to-ace, one-card waste draw | https://www.pagat.com/solitaire/golf.html | 4/8/9-card variants |
| Canfield | 10-card descending, single foundation, waste of 5 | https://www.pagat.com/solitaire/canfield.html | alternate layouts, 3- and 4-suit foundations |
| Yukon | 7-column tableau, king-to-ace, single foundation | https://www.pagat.com/solitaire/yukon.html | Multi-suit stacking variants |
| Forty Thieves | 104-card double-deck, 8 tableau columns | https://www.pagat.com/solitaire/fortythieves.html | Single-deck variants |
| Accordion | 4-tableau (or 7) accordion layout, king-to-ace | https://www.pagat.com/solitaire/accordion.html | Modified layouts |
| Baker's Dozen | 13-tableau columns, king-to-ace | https://www.pagat.com/solitaire/bakersdozen.html | Alternate column counts |
| Gaps / Montana | 4-column tableau, king-to-ace, single foundation | https://www.pagat.com/solitaire/gaps.html | Alternate variants |
| La Belle Lucie | 7-tableau, king-to-ace, single foundation, four suits | https://www.pagat.com/solitaire/lucie.html | Two-deck variants |
| Aces Up | Single-tableau (one card per column of 1-14), all aces on one foundation | https://www.pagat.com/solitaire/aces.html | Alternate scoring |

All ten are single-player, no bidding, no dealer rotation. The mechanics (tableau, stock, waste, foundation) are all already expressible in the base DSL in the style of Klondike (decision 0005/0006).

## Consequences

- Each game can be built as a solitaire ruleset in `proposed-rulesets/0038/<game>.ruleset.json`, one per step, each with its tests and a 1,000-game playtest when built.
- The choice is a proposal for Mahler's review (this file is the record), not an automatic commit.
