# 0038 — Pyramid, Golf (Patience), Canfield, Yukon, Forty Thieves, Accordion, Baker's Dozen, Gaps / Montana, La Belle Lucie, and Aces Up are blocked: each requires an exact original profile and secondary source to be selected before implementation

## Context

Ten **patience / solitaire** games appear consecutively in the catalogue (`docs/CATALOGUE.md:97–106`):

| Game | Deck | Players | Catalogue note |
|---|---|---|---|
| Pyramid | French 52 (104 for Forty Thieves) | 1 | Exact original profile and secondary source to be selected before implementation. |
| Golf (Patience) | French 52 (104 for Forty Thieves) | 1 | Exact original profile and secondary source to be selected before implementation. |
| Canfield | French 52 (104 for Forty Thieves) | 1 | Exact original profile and secondary source to be selected before implementation. |
| Yukon | French 52 (104 for Forty Thieves) | 1 | Exact original profile and secondary source to be selected before implementation. |
| Forty Thieves | French 52 (104 for Forty Thieves) | 1 | Exact original profile and secondary source to be selected before implementation. |
| Accordion | French 52 (104 for Forty Thieves) | 1 | Exact original profile and secondary source to be selected before implementation. |
| Baker's Dozen | French 52 (104 for Forty Thieves) | 1 | Exact original profile and secondary source to be selected before implementation. |
| Gaps / Montana | French 52 (104 for Forty Thieves) | 1 | Exact original profile and secondary source to be selected before implementation. |
| La Belle Lucie | French 52 (104 for Forty Thieves) | 1 | Exact original profile and secondary source to be selected before implementation. |
| Aces Up | French 52 (104 for Forty Thieves) | 1 | Exact original profile and secondary source to be selected before implementation. |

All ten share the **same catalogue note** and the **same Pagat reference** (`solitaire/card.html`). Each is a distinct solitaire with its own tableau layout, stock/waste structure, and win condition, and each has **multiple documented variants** (e.g. Pyramid's card count, Canfield's waste size, Forty Thieves' 104-card deck).

## Decision

All five are recorded as **blocked** under Needs the Maintainer. One shared decisive blocker:

1. **An exact original profile and secondary source must be selected before implementation.** The catalogue note is explicit and identical for all five: **"Exact original profile and secondary source to be selected before implementation."** A solitaire ruleset that is **consistent and valid against the schema** requires a single authoritative source to pin down the exact tableau layout, stock/waste size, draw rule, and win condition. Selecting that source (which variant, which reference) is a **maintainer judgment call**, not something the agent can decide unilaterally. This is the same blocker class as **Newmarket** (decision 0036, "dedicated exact source required").

The deck (French 52, or 104 for Forty Thieves), the solitaire structure (tableau, stock, waste, foundations), and the win condition are expressible in the DSL (in the style of **Klondike**, **FreeCell**, and **Spider**); only the **source selection** is the blocker.

## Consequences

- Pyramid, Golf (Patience), Canfield, Yukon, Forty Thieves, Accordion, Baker's Dozen, Gaps / Montana, La Belle Lucie, and Aces Up are not built in M5; they are listed under Needs the Maintainer in `STATUS.md`.
- Once an exact original profile and secondary source are selected (maintainer), each can be built as a solitaire in the style of Klondike / FreeCell / Spider.
- The deck, the solitaire structure, and the win condition are expressible; only the source selection is the blocker.
