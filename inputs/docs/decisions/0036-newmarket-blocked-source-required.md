# 0036 — Newmarket is blocked: the catalogue requires a dedicated exact source to be selected before implementation

## Context

Newmarket (catalogue: `docs/CATALOGUE.md:95`) is a **stops / layout** game on the **French 52** deck (3–8 players, best 4), with the catalogue note **"Play-money stakes only; dedicated exact source required."**

Newmarket is a member of the **stops** family (Pagat, `stops/`): a shared stock is dealt out in fixed patterns and players race to complete a **stop** (a defined combination of cards) and call it, the stock is then exhausted and the game ends, and the players score by how close they got to a stop. It is traditionally played for **play-money stakes**.

## Decision

Newmarket is recorded as **blocked** under Needs the Maintainer. One decisive blocker:

1. **A dedicated exact source is required before implementation.** The catalogue note is explicit: **"dedicated exact source required."** Newmarket is a specific stops variant with several documented house-rule differences (the exact stop combinations, the deal pattern, the scoring table, and the stake structure). Building a ruleset that is **consistent and valid against the schema** requires a single authoritative source to pin those details down. Selecting that source is a **maintainer judgment call** (which reference is authoritative), not something the agent can decide unilaterally. This is the same blocker class as **Pyramid** and **Golf (Patience)** (catalogue rows 96–97: "Exact original profile and secondary source to be selected before implementation").

The deck (French 52), the stops/layout structure, and the first-to-stop end condition are expressible in the DSL; only the **source selection** is the blocker.

## Consequences

- Newmarket is not built in M5; it is listed under Needs the Maintainer in `STATUS.md`.
- Once a dedicated exact source is selected (maintainer), the ruleset can be built as a stops game in the style of **Russian Bank** (decision 0030) and **Spite and Malice** (decision 0031).
- The deck, the stops/layout structure, and the end condition are expressible; only the source selection is the blocker.
