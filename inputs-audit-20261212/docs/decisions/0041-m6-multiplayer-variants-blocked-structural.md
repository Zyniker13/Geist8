# 0041 — M6 multi-player and structural variants are blocked: they change player count, teams, or deal size, which a variant overlay cannot express

- **Date:** 2026-12-02
- **Status:** accepted (blockers recorded; the affected variants stay deferred)

## Context

M6 builds the variants each game's notes name, as separate `parlor.overlay/1`
files like the Contract Bridge Chicago example. An overlay can only patch the
structure of the base ruleset it extends: it may add/replace/append/remove
fields, but it cannot change the game's fundamental shape in ways the base does
not already support. The named M6 variants fall into two groups.

**Expressible (built):** the Durak **transfer** (Perevodnoy) variant adds one
defensive action to the existing `beating.turn` mechanic of the 2–6-player base;
it is a clean overlay (decision 0040).

**Blocked — structural (this decision):** the remaining named variants each change
something the base ruleset does not model:

- **Briscola** three-, four- (partnership) and six-player variants. The base is
  two players, `teams: none`, a three-card deal. The multi-player forms are
  partnership games (Pagat: four-player is two teams of two; six-player is two
  teams of three) with different deal sizes. A variant overlay cannot add
  partnership teams to a two-player, no-teams base, nor restructure the deal.
- **Scopa** three-, four- (partnership) and six-player variants. Same shape: the
  base is two players, `teams: none`, a three-card deal with a four-card table;
  the multi-player forms are partnership games.
- **Cassino** three- and four-player forms. The base is two players, `teams:
  none`, a ten-card deal. Pagat's Cassino deals **four** cards to each player in
  rounds (four deals for three players, three for four) — the notes' "seven each"
  premise was wrong — and the four-player form is partnerships. The deal size and
  team structure both differ from the base.
- **Pitch** 5-, 7- and 10-point scoring options. These are partnership bidding
  games (a different structure from the base cutthroat Pitch), not a scoring
  overlay.
- **Briscola** called-briscola (a named trump suit). Pagat's standard Briscola
  sets the trump suit from the turned-up card; no clean Pagat source describes a
  "named trump suit" variant, so it cannot be sourced.

**Deferred — pending source (not structurally blocked):**

- **Skat** full ISkO/DSkV overbidding ladder (König, Dulle, etc.). This is a
  scoring extension (game-value multipliers by margin over the 60-point line),
  not a structural change, so it *may* be expressible as an overlay. It is
  deferred because the exact ladder tiers cannot be verified: the official ISkO
  source (skatgericht.dskv.de) is a JavaScript-rendered page with no extractable
  text, and Pagat's Skat page does not give the margin-to-multiplier table. The
  base models a simplified double (SKT-6.5).

## Decision

Record the structurally-blocked M6 variants (Briscola/Scopa/Cassino multi-player,
Pitch 5/7/10-point, Briscola called-briscola) as **blocked**: a variant overlay
cannot change a game's player count, add partnership teams, or restructure the
deal, and the base rulesets for Briscola, Scopa and Cassino are two-player,
no-teams. These are structural changes, not patches. The Durak transfer is the
only named M6 variant that is a clean overlay, and it is built (0040).

The Skat full overbidding ladder is **deferred pending source**, not blocked: it
is a scoring extension that may be expressible as an overlay, but its exact tiers
have not yet been verified against Pagat.

## Consequences

- The blocked variants stay in each game's notes under "Not modelled (deferred)"
  with the reason (structural change / no source), and are listed here.
- If the DSL later gains partnership-team support and player-count-dependent
  deals, the Briscola/Scopa/Cassino multi-player forms become buildable.
- The Cassino notes' "seven each" deal claim is corrected to Pagat's four-card
  round deal.
