# Official Rules Assessment

Date: 2026-12-12. Every ruleset in `rulesets/` and `examples/` (36 files) was compared with the official rules of its game where a governing body publishes them, and otherwise with at least two independent published descriptions. Each game's note in `docs/notes/` has the full comparison under "Official-rules assessment": sources with links, other rulesets of the same game, every fix, every difference kept, and what could not be checked. This page is the index. Policy and reasons are in decision 0047.

Nothing here has been run on the Parlor engine.

## What counts as official, and what was usable

- Official means published by a body that governs the game: a federation, league or congress, or the club whose laws are the accepted code.
- Usability is our working judgment, not a legal opinion, and the maintainer may overrule it. The rules of a game are free to use; the wording of a rulebook is not. A source was used when it can be read freely on its publisher's own site with no sign-up, payment or terms to accept. Only facts were compared; every rule text here is in our own words.
- No source was set aside because of a claim over the rules themselves. Several official documents carry "all rights reserved" or no-reproduction notices (bridge, cribbage, Skat, Belote); they restrict copying, and nothing was copied.

## Games with official rules

| Ruleset | Official document read | Result |
| --- | --- | --- |
| `contract-bridge.rubber` | ACBL, Laws of Rubber Bridge 2014 | Two rule texts corrected (rubber bonus, honors). Scoring numbers live in the engine helper. |
| `contract-bridge.chicago` | Same book, Appendix 4 (four-deal bridge) | Rewritten: vulnerability by dealer, part-scores carry, 300 or 500 for game, 100 on the fourth deal, passed deal redealt. |
| `cribbage.six-card` | American Cribbage Congress, Tournament Rules 2025 | One rule text corrected (skunk lines). No number wrong. |
| `skat.standard` | International Skat Order, November 2022 | Failed announcements now lose at the announced level. All other values agree. |
| `belote.standard` | Fédération Française de Belote, rules page and 2016 rules | Six fixes: contract needs more than half, level deal, capot, both sides past the target, low cut, comparing declarations. |
| `whist.standard` | English club code of 1864 (as printed in 1889) | First dealer by low cut. Defaults match the code. |
| `euchre.standard` | World Euchre Federation tournament rules (open page) | Two text and tag corrections. The federation's standard-rules document is set aside: sign-up needed. |
| `manille.standard` | IWWA tournament rules for Manille, version 3, 2026 | No redouble at no trumps. The file stays the social game to 101, which no body governs. |
| `gin-rummy.standard` | Gin Rummy Association rules | The association governs a different form (knock card). The file is classic gin and agrees with Pagat and Bicycle. Ties now shared. |

Other official forms named in the notes and compared separately: duplicate bridge (WBF 2017 laws; only Laws 1, 2 and 22 could be read), Belote with and without declarations, Skat tournament scoring, American whist to seven, Euchre tournament play, Manille tournament play.

## Official rules exist but could not be read

| Game | Body | What stopped it |
| --- | --- | --- |
| Euchre | World Euchre Federation, Official Rules for Standard North American Euchre | Offered only as a download after sign-up. |
| Double-Deck Pinochle | National Pinochle Association | Its site links no rules document. |
| Whist (American) | American Whist League laws, 1893 | No readable copy found. |
| Scopa, Briscola | The Italian scopone federation governs scopone only | Its site did not open. |
| Duplicate bridge scoring | WBF Laws 2017, Law 77 | The document could only be read as far as Law 41. |
| Skat in English | ISPA-World | No English edition found on an official site. The German edition was read. |

## Games with no governing body

Compared with the Pagat page and one independent source each (Bicycle, Denexa, Solitaire Laboratory or Wikipedia, as each note says).

| Ruleset | Rule fixes |
| --- | --- |
| `hearts.standard` | None. |
| `pitch.standard` | None. |
| `spades.standard` | None. |
| `oh-hell.standard` | None. |
| `pinochle.standard` | Classification now names the partnership game. No rule wrong. |
| `pinochle.double-deck` | None. |
| `briscola.standard` | Card order was listed strongest first, so the two beat the ace; now weakest first. Deal passes right. |
| `scopa.standard` | Rule texts: a single matching card must be taken before a sum; the last capture is never a sweep; no primiera without all four suits. The first two are not yet encoded. |
| `cassino.standard` | None. |
| `rummy.standard`, `five-hundred-rummy.standard`, `golf.standard`, `crazy-eights.standard`, `go-fish.standard` | None. |
| `durak.standard` | With four players every non-defender may throw in; attacker priority; an attack may open with several cards of one rank. |
| `durak.transfer` | A transfer may add more than one card of the rank. |
| `president.standard`, `sevens.standard`, `beggar-my-neighbor.standard` | None. |
| `old-maid.standard` | After a player goes out on a drawn pair, the next player offers their hand instead of drawing. |
| `war.standard` | When both players are short for a war, the one with fewer cards loses. |
| `concentration.standard` | One point a pair. Sources found. |
| `klondike.standard`, `freecell.standard`, `spite-and-malice.standard` | None. Sources replaced with pages that exist. |
| `spider.standard` | Layout is now 54 cards dealt and 50 in stock. |
| `russian-bank.standard` | A blocked game now ends. |
| `hearts.house-example` | House overlay, still valid against Hearts 1.0.1. |

## Decisions left to the maintainer

Each is explained in the game's note. None was changed without a source.

- Chicago: vulnerable side on deals two and three. The file follows the law book's appendix (dealer's side); modern practice is often the other side.
- Belote: whether declarations are on by default (the federation's two texts differ), and the level-deal rule (optional in the 2016 rules).
- Manille: social game to 101 or the tournament form.
- Pitch: whether Low goes to the side that wins it or the side dealt it.
- Spider: the 54 and 50 layout follows two of three sources; the older 50 and 54 layout is the third.
- Russian Bank: how long a blocked game runs before it ends is our own reading.
- War and Beggar My Neighbor: no source gives a stopping rule for a game that never ends, so the files have none.
- Durak: the exchange of the trump six, in Pagat's main rules, is not modelled.
- Crazy Eights: the last-card call. Cassino: sweeps off by default. Cribbage: the skunk line for a game to 61 has no source.
- Scopa: the capture phase must be rewritten before its encoding can follow the corrected texts.
- The engine's copies of the six example files need the same edits, and its honors helper counts both partners' hands where the law requires one hand.
