# 0040 — Durak transfer variant (M6)

## Context

M6 builds the variants each game's notes name, as separate overlay files like the
Contract Bridge Chicago example. The Durak notes named the transfer variant
explicitly as "a separate overlay; M6". The base `durak.standard` ruleset is a
`beating.turn` game for 2–6 players; the transfer (Perevodnoy) variant adds one
defensive action: instead of beating or taking an attack, a defender holding a
card of the same rank as the first attack card may play it, become the attacker,
and pass the attack to the next player in turn.

## Decision

Add `rulesets/durak.transfer.variant.json`, a `parlor.overlay/1` variant that
extends `durak.standard@^1.0`. It patches the `play` phase's `defend` block to add
a `transfer` action (enabled when the defender holds a card of equal rank to the
first attack card; the defender plays one such card, becomes the attacker against
the next seat, and the unbeaten attack cards carry over), and sets the
replenish order after a transferred attack to attackers-then-defender. Two rules
are appended: `DUK-T.1` (the transfer action and its limits) and `DUK-T.2`
(replenish order). The base ruleset is unchanged.

## Consequences

- The transfer is expressed as an additional defensive option inside the existing
  `beating.turn` mechanic, so the base game's beating, throw-in, scoring and
  target rules are inherited untouched.
- The "cannot transfer if the new defender cannot beat off" limit and the
  "already-beaten cards cannot be re-transferred" limit are recorded in the rule
  text; the engine's `beating.turn` mechanic is expected to enforce them.
- The other named Durak variants (Dob, full 52-card deck) remain deferred; they
  are not clean overlays of the base.
