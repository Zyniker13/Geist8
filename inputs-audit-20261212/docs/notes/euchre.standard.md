# Euchre (euchre.standard)

## Official-rules assessment (2026-12-12)

- Official rules: the World Euchre Federation, which describes itself as the organization that governs and promotes the game, publishes "The Official Rules for Standard North American Euchre". That document was not read: its page offers it only after sign-up. The federation's tournament rules for the World Euchre Championship (revised 2025) are open on its site and were read. No other governing body was found; Pagat and Wikipedia name none.
- Sources compared:
  - [WEF: World Euchre Championship tournament rules](https://www.worldeuchrefederation.com/world-euchre-championship-tournament-euchre-rules), official for that event, read 2026-12-12. Copyright World Euchre Federation.
  - [WEF: How to Play Euchre](https://www.worldeuchrefederation.com/how-to-play-euchre), the federation's own open guide to the standard North American game, not its official rules document, read 2026-12-12.
  - [Pagat: Euchre](https://www.pagat.com/euchre/euchre.html), authoritative, not official, read 2026-12-12. Copyright John McLeod.
  - [Bicycle: Euchre](https://bicyclecards.com/how-to-play/euchre), authoritative, not official, read 2026-12-12. Copyright Bicycle Cards.
  - [Wikipedia: Euchre](https://en.wikipedia.org/wiki/Euchre), cross-check for first dealer and lead, read 2026-12-12.
- Usable: yes for the four pages above, which are open on their publishers' sites with no sign-up, payment or terms to accept. We compared facts and wrote our own words. This is our judgment.
- Set aside: [WEF: Official Rules of Euchre](https://www.worldeuchrefederation.com/official-rules-of-euchre). The page gives the rules only as a download in exchange for signing up. It stays in `sources` without a date because it is the named official document, but nothing in the file rests on it.

### Other rulesets of this game

- WEF standard North American game (open guide): 24 cards, five each in batches of two and three, two rounds to make trump, deal passes to the left if all pass twice, game to 10. Our file follows this form on every point the guide states.
- WEF tournament rules: the same game with three differences. The dealer must name trump if all pass twice (our `stickTheDealer` option, off by default). A player who makes trump must hold at least one trump, the left bower counting (not in our file). A game is twelve deals and the event is won on total points, not a race to a target (not in our file).
- Bicycle: the same game, described for a pack of 32, 28 or 24 cards, with a game of 5, 7 or 10 points as agreed. Our file is the 24-card game to 10, and `target` covers 5 and 7.
- British Euchre (Pagat's main description): a joker as top trump, game usually to 11, any player may go alone including a defender, and the player to the left of a lone player leads. Not this file.
- Elsewhere outside the United States (Pagat): if the dealer's partner orders up, that player must play alone. Not this file.

### Differences found and fixed

- EUC-3.4, text and tag. The text said only that the player to the dealer's left leads. The encoded lead already moves to the next player in turn when that player sits out a lone hand, which is the rule Bicycle gives. The text now says so, and the lead carries the rule id (`firstLeaderRule`).
- EUC-4.2, tag only. The two points for a euchre were filed under EUC-4.1. The effect now carries EUC-4.2. No number changed.
- Sources: dates added for the pages read; the federation's tournament rules and guide and the Bicycle page added.

### Differences kept

- First dealer by first jack. No source read gives exactly this. Pagat gives the first black jack as a common North American method; Bicycle and Wikipedia give a draw with the lowest card dealing. The engine knows `firstJack` and `lowCut` but has no black-jack form. The choice does not affect play. Needs a decision.
- Lead against a lone hand: ours follows Bicycle (dealer's left, or the next player in turn). Pagat's main rules give the lead to the player on the lone player's left. The federation pages do not address it.
- All pass twice: the next dealer deals, as in Pagat, Bicycle and the federation's guide. The federation's tournament rules use stick the dealer instead, which is our option.
- Going alone is declared with the call that makes trump, as in Bicycle. Pagat allows it at any time before the first lead.
- Only the maker may go alone. Pagat's main rules also let a defender go alone.
- Deal in a three then a two. All sources allow either order.
- Game to 10: Pagat's North American section and the federation's guide. Bicycle leaves it to agreement among 5, 7 and 10.
- All scoring numbers match every source: 1 for three or four tricks, 2 for a march, 4 for a lone march, 1 for a lone hand taking three or four, 2 to the defenders for a euchre.

### Cannot be expressed yet

- A game of a fixed number of deals won on total points (federation tournament form).
- Penalties for reneging and for exposed cards. The engine does not allow an illegal play.
- Whether the `redeal` action hands the deal to the next dealer is the engine's to guarantee; the rule text says it does, as every source does.

### Not checked

- The federation's official rules document: the site asks for sign-up before it gives the file.

### Engine copy

- The engine's plan holds the same file. It was identical before this change and needs the same edits to EUC-3.4, the two rule tags and `sources`.
