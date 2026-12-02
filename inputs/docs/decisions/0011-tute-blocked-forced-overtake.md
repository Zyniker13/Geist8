# 0011 — Tute is blocked: the forced overtake is a dynamic, trick-state-dependent play obligation the DSL's trick-play mechanic does not evidence

## Context

Tute (catalogue: `docs/CATALOGUE.md:60`) is a Spanish 40-card, four-player partnership point-trick game. Its structure — the deck (french-52 minus 8/9/10 per suit), the ten-card deal, trump by the last card dealt, follow-suit, the card values (ace 11, three 10, king 4, horse/queen 3, jack 2), the +10 for the last trick, and the king-and-horse declarations (20 for a non-trump suit, 40 for trump) — is expressible via the Belote/Briscola template.

The catalogue names Tute by its **forced trump/head rules**: "Subject to the necessity of following suit, players are also obliged to play a card which beats the best card so far played to the trick if they can." This is the **forced overtake** — a player who can beat the current best card in the trick *must* do so (and, when unable to follow suit, must play a trump that beats the highest trump if they can). It is what makes Tute's play distinct from Belote and Briscola.

## Decision

Tute is recorded as **blocked** under Needs the Maintainer. The forced overtake is a **dynamic, trick-state-dependent** obligation: the set of legal plays changes as the trick fills, because it depends on the best card played so far. The DSL's trick-play mechanic expresses `follow.mustFollow` (a static follow-suit constraint) and `winner`/`strength` (who wins the trick), but has no `mustBeat`/overtrump constraint, and the trick-play `playAllowed`/`leadAllowed` predicates are static (they do not depend on the current trick contents). The authoritative Swift `rules-cli` validator is not in this repository, so there is no evidence in the repo that a dynamic must-beat obligation is expressible, and none can be confirmed here.

## Consequences

- Tute is not built in M4; it is listed under Needs the Maintainer in `STATUS.md`.
- The rest of Tute's structure (deck, deal, trump, values, last-trick bonus, king-and-horse declarations) is expressible and would be the starting point if a must-beat constraint is added to the DSL.
- This is the same blocker class as Brisca's arrastre (decision 0009): a mid-trick, trick-state-dependent forced-play obligation.
