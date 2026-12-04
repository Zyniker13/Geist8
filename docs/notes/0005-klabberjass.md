# Klabberjass (proposed ruleset, proposal 0005)

**Status:** proposed — exercises `players.teams: "assigned"` (proposal 0005),
not in the catalogue. Decision 0018 records the card-based partnership as the
first and independent blocker.

## Source

Rules written from the public description at https://www.pagat.com/jass/klabberjass.html,
in our own words. No rulebook text copied.

## What it uses

- `players: {"teams": "assigned"}` with the seat var `team`
  (`"initial": "null"`) — proposal 0005. The assignment effect runs in
  `deal.then`: each seat with an ace joins the partnership of the first two
  ace holders in seating order; everyone else is the opposing side.
- `deck: {"base": "french-52", "remove": [2s..6s]}` — the 32-card Skat pack.
- Trump: the last card dealt names the trump suit (`lastDealt().suit`) — the
  real game turns the second-to-last card face up; see simplifications.
- `trick-play` with jass point values (jass 20 is NOT used here — see
  below), last trick +10, deal winner = more card points, ties to the
  opponents (both sides equal ⇒ no point), running score to a target.

## Deliberate simplifications (naive-policy constraints)

- **Partnership by ace holdings, not by the face-up dealing procedure.** The
  real rule deals face up one at a time until the first ace appears, keeps
  dealing (skipping that player) until the second ace appears, and those two
  players are partners. The engine's deal mechanic cannot stop mid-deal on a
  condition, so the ruleset deals the full 8-card hands and assigns the
  partnership from the dealt hands: the first two ace holders in seating
  order are partners. With all four aces out this is equivalent; with an
  aceless holder the difference is only *which two* ace holders pair.
- **Fewer than two ace-holders is possible** (one hand can hold several
  aces): then that side is one seat against three, and the deal still plays
  (the assignment leaves the rest on team 0).
- **Kontra / Re / Schenken are not modelled** (out-of-turn calls, decision
  0006/0012 class); the deal value is fixed at 1.
- **Sequence melds (Terz/Halber/Belle) are not modelled** (comparative
  declaration scoring, decision 0013 class); card points only.
- **The forced overtrump/undertrump is not modelled** (decision 0011 class);
  `follow.mustFollow` only.
- **The trump-suit card stays in its holder's hand** and is played as an
  ordinary card of the trump suit; the "second-to-last card dealt" exposure
  position is replaced by the last card dealt (the deal mechanic cannot
  flip a mid-packet card face up).
- Card points are the standard ace 11 / ten 10 / king 4 / queen 3 / jack 2
  shape; the catalogue's jass-20/mi-14 values belong to the Swiss jass family
  and are not used here.

## Playtest expectations

1,000-game playtest: all games finish; the partnership is assigned from the
dealt aces every deal; the last-trick bonus and the deal-point comparison
land on the assigned teams.
