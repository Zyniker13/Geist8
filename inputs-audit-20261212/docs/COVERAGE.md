# Coverage

Catalogue status for every entry in `docs/CATALOGUE.md` (94 games).

- **Done:** 34 games — a ruleset (or, for the Wave 1 core, an example) on disk, valid against the schema and consistent.
- **Blocked:** 51 games — not expressible in the DSL, each with a reason (decision file where one exists).
- **Skipped (Wave C, casino):** 9 games — out of scope for this build.

Total: 94 = 34 + 51 + 9.

The candidate additions in section 7 of `docs/CATALOGUE.md` are proposals and are not counted here.

## Done (34)

| Game | Wave | Ruleset |
| --- | --- | --- |
| Contract Bridge | 1 | `contract-bridge.rubber` |
| Hearts | 1 | `hearts.standard` |
| Euchre | 1 | `euchre.standard` |
| Cribbage | 1 | `cribbage.six-card` |
| Spades | 1 | `spades.standard` |
| Gin Rummy | 1 | `gin-rummy.standard` |
| Crazy Eights | 1 | `crazy-eights.standard` |
| Go Fish | 1 | `go-fish.standard` |
| Klondike | 1 | `klondike.standard` |
| FreeCell | 1 | `freecell.standard` |
| Spider | 2 | `spider.standard` |
| Whist | 2 | `whist.standard` |
| Oh Hell | 2 | `oh-hell.standard` |
| Rummy | 2 | `rummy.standard` |
| 500 Rummy | 2 | `five-hundred-rummy.standard` |
| Pinochle | 2 | `pinochle.standard` |
| Double-Deck Pinochle | 2 | `pinochle.double-deck` |
| Sevens (Fan Tan) | 2 | `sevens.standard` |
| Golf | 2 | `golf.standard` |
| President | 2 | `president.standard` |
| Durak | 2 | `durak.standard` |
| Pitch (Setback) | 2 | `pitch.standard` |
| Skat | 3 | `skat.standard` |
| Belote | 3 | `belote.standard` |
| Briscola | 3 | `briscola.standard` |
| Scopa | 3 | `scopa.standard` |
| Cassino (Casino) | 3 | `cassino.standard` |
| Manille | 4 | `manille.standard` |
| Old Maid | 4 | `old-maid.standard` |
| War | 4 | `war.standard` |
| Concentration | 4 | `concentration.standard` |
| Beggar My Neighbor | 4 | `beggar-my-neighbor.standard` |
| Russian Bank | 4 | `russian-bank.standard` |
| Spite and Malice | 4 | `spite-and-malice.standard` |

## Blocked (51)

| Game | Wave | Reason / decision |
| --- | --- | --- |
| Bid Whist | 2 | docs/decisions/0042-bid-whist-blocked-jokers-kitty.md |
| Canasta | 2 | docs/decisions/0043-canasta-blocked-joker-wild-card.md |
| Bavarian Schafkopf | 3 | docs/decisions/0004-schafkopf-blocked-no-post-bid-choice.md |
| Sheepshead | 3 | docs/decisions/0005-hidden-teams-by-card-holding.md |
| Doppelkopf | 3 | docs/decisions/0005-hidden-teams-by-card-holding.md |
| Coinche / Contrée | 3 | docs/decisions/0006-coinche-blocked-out-of-turn-auction.md |
| Klaverjassen | 3 | docs/decisions/0007-klaverjassen-blocked-trick-combination-roem.md |
| Schieber Jass | 3 | docs/decisions/0008-schieber-jass-blocked-two-seat-push.md |
| Brisca | 3 | docs/decisions/0009-brisca-blocked-mid-trick-exchange-arrastre.md |
| Escoba | 3 | docs/decisions/0010-escoba-blocked-complement-capture.md |
| Tute | 3 | docs/decisions/0011-tute-blocked-forced-overtake.md |
| Mus | 3 | docs/decisions/0012-mus-blocked-vying-mechanic.md |
| Piquet | 3 | docs/decisions/0013-piquet-blocked-repique-pique.md |
| Bezique | 3 | docs/decisions/0014-bezique-blocked-meld-reuse.md |
| French Tarot | 3 | docs/decisions/0044-french-tarot-blocked-special-trumps-two-phase.md |
| Königrufen | 3 | docs/decisions/0015-koenigrufen-blocked-tarock-deck.md |
| Schnapsen | 3 | docs/decisions/0016-schnapsen-blocked-closing-overtake.md |
| Sixty-Six | 3 | docs/decisions/0016-schnapsen-blocked-closing-overtake.md |
| Dreiertarock | 4 | docs/decisions/0015-koenigrufen-blocked-tarock-deck.md |
| Tressette | 4 | docs/decisions/0017-tressette-blocked-third-points.md |
| Klabberjass | 4 | docs/decisions/0018-klabberjass-blocked-card-based-partnership.md |
| Écarté | 4 | docs/decisions/0019-ecarte-blocked-proposal-exchange.md |
| Napoleon (Nap) | 4 | docs/decisions/0020-napoleon-blocked-first-lead-trump.md |
| Five Hundred | 4 | docs/decisions/0021-five-hundred-blocked-joker-wild-card.md |
| Bid Euchre | 4 | docs/decisions/0022-bid-euchre-blocked-numeric-bid.md |
| Pedro / Cinch | 4 | docs/decisions/0023-pedro-cinch-blocked-purge-replenish.md |
| Preferans | 4 | docs/decisions/0024-preferans-blocked-whist-round.md |
| Ninety-Nine (Trick Game) | 4 | docs/decisions/0025-ninety-nine-trick-blocked-premium-round.md |
| Ninety-Nine (Adding Game) | 4 | docs/decisions/0026-ninety-nine-adding-blocked-nonmonotonic-total.md |
| Thirty-One (Scat) | 4 | docs/decisions/0027-thirty-one-scat-blocked-knock-lives.md |
| Hand and Foot | 4 | docs/decisions/0028-hand-foot-blocked-joker-wild-card.md |
| Contract Rummy | 4 | docs/decisions/0029-contract-rummy-blocked-joker-wild-card.md |
| Kalooki / Kalookie | 4 | docs/decisions/0030-kalooki-blocked-joker-wild-card.md |
| Chinchón | 4 | docs/decisions/0031-chinchon-blocked-run-of-seven-auto-win.md |
| Snap | 4 | docs/decisions/0032-snap-blocked-real-time-slapping.md |
| Egyptian Ratscrew | 4 | docs/decisions/0033-egyptian-ratscrew-blocked-real-time-slapping.md |
| Spit / Speed | 4 | docs/decisions/0034-spit-speed-blocked-real-time-race.md |
| Cheat (I Doubt It) | 4 | docs/decisions/0035-cheat-blocked-bluff-claim-challenge.md |
| Newmarket | 4 | docs/decisions/0036-newmarket-blocked-source-required.md |
| Michigan / Tripoli | 4 | docs/decisions/0037-michigan-tripoli-blocked-three-part-session.md |
| Pyramid | 4 | docs/decisions/0038-solitaire-source-selection-blocked.md |
| Golf (Patience) | 4 | docs/decisions/0038-solitaire-source-selection-blocked.md |
| Canfield | 4 | docs/decisions/0038-solitaire-source-selection-blocked.md |
| Yukon | 4 | docs/decisions/0038-solitaire-source-selection-blocked.md |
| Forty Thieves | 4 | docs/decisions/0038-solitaire-source-selection-blocked.md |
| Accordion | 4 | docs/decisions/0038-solitaire-source-selection-blocked.md |
| Baker’s Dozen | 4 | docs/decisions/0038-solitaire-source-selection-blocked.md |
| Gaps / Montana | 4 | docs/decisions/0038-solitaire-source-selection-blocked.md |
| La Belle Lucie | 4 | docs/decisions/0038-solitaire-source-selection-blocked.md |
| Aces Up | 4 | docs/decisions/0038-solitaire-source-selection-blocked.md |
| Truco | 4 | docs/decisions/0039-truco-blocked-betting-raising-bluff.md |

## Skipped — Wave C, casino (9)

| Game | Wave |
| --- | --- |
| Blackjack | C |
| Baccarat | C |
| Texas Hold’em | C |
| Omaha | C |
| Five-Card Draw | C |
| Seven-Card Stud | C |
| Three-Card Brag | C |
| Sette e Mezzo | C |
| Bourré | C |
