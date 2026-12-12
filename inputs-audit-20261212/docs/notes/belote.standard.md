# Belote (belote.standard)

- Rule sources: the French Belote Federation's [rules page](https://www.ffbelote.org/reglements-de-la-belote-avec-ou-sans-annonce/) and its [official rules of 27 January 2016](https://www.ffbelote.org/documents/regles-officielles-de-la-Belote-27-01-2016.pdf) (official), and [Pagat: Belote](https://www.pagat.com/jass/belote.html), all read 2026-12-12.
- Mechanic family: `deal` (twice), `auction.rounds` (twice), `trick-play`, `score`.

## Variant choices

- Classic Belote for four in partnerships with a turned card and two rounds of taking, then the second part of the deal.
- Declarations are on by default (`declarations`): only the side with the best declaration scores. Belote and rebelote always count.
- The taker's side must score more than the other side. A side that fails is inside and the other side scores 162 plus all declarations. A level deal sets the taker's points aside for the winners of the next deal. Game is 1000 by default.

## Inferred or simplified

- Play runs clockwise here. In France the game runs anticlockwise; the two are mirror images and no rule depends on the direction.
- Declarations are found and compared by the engine from the hands as dealt, through a `belote.declarations` helper. At the table they are announced and shown during the first two tricks.
- Belote and rebelote are credited when the king and queen of trumps were dealt to one hand, without an announcement.
- A capot scores 252 plus the declarations of both sides for whichever side makes it, as the federation's page has it.
- The score for cards is not rounded.
- The first dealer is found by a low cut: the lowest card deals, as in the federation's rules.
- Nothing here has been run. The Parlor engine is not in this repository.

## Official-rules assessment (2026-12-12)

- Official rules: Fédération Française de Belote. Two texts: the federation's rules page, which gives Belote with declarations as its main text and Belote without declarations as an annex, and the document "Règles officielles de belote", version of 27 January 2016, which says classic Belote is played without declarations and leaves declarations to other rules.
- Sources compared:
  - https://www.ffbelote.org/reglements-de-la-belote-avec-ou-sans-annonce/, official, read 2026-12-12.
  - https://www.ffbelote.org/documents/regles-officielles-de-la-Belote-27-01-2016.pdf, official, read 2026-12-12.
  - https://www.pagat.com/jass/belote.html, authoritative, not official, read 2026-12-12.
- Usable: yes, in our judgment. Both texts are freely readable on the federation's own site with no sign-up, payment or terms to accept. The page carries a notice that it is protected and may not be reproduced without the federation's consent; the 2016 document carries no notice. Nothing is reproduced here, only facts are compared.
- Set aside: nothing. The federation's separate rules for Belote Contrée and Coinche are other games and were not read.

### Other rulesets of this game

- With declarations (federation page, main text; Pagat main description): the file's default, `declarations` on. Agrees after the fixes below.
- Without declarations (federation page, annex; the 2016 official rules, which call this the classic game): the file with `declarations` off. Only belote and rebelote, card points and the last trick count. Agrees after the fixes below. Which of the two should be the default is a choice for the maintainer: the federation's two texts point different ways.
- The 2016 rules leave three things to the organiser: whether a level deal uses the set-aside rule or counts as made or as failed, whether scores are rounded to the nearest ten, and whether a game is a number of points or a number of deals. The file uses the set-aside rule, exact points and a points target.
- Pagat's main description differs from the federation: a level deal counts as made, and a game in which both sides pass the target on the same deal is drawn. The file followed Pagat on both and now follows the federation.
- Sans atout and tout atout deals (annex of both federation texts), Belote Contrée and Coinche (separate federation rules), and the two-player Belote Découverte (Pagat): not offered.

### Differences found and fixed

- Making the contract (BEL-5.2, summary): the file let the taker's side win with as many points as the other side. It now needs strictly more. Source: 2016 rules 10.1.1; federation page.
- Level deal (new BEL-5.5, new match variable `held`): the file had no such case. Now the other side scores its points at once, the taker's side scores nothing, and its points are set aside for the side that wins the next deal. Source: 2016 rules 10.1.3; federation page; Pagat lists it as a variation.
- Capot by the taker's side (BEL-5.4): the file gave the takers 252 and their own declarations only. They now also score the other side's declarations, as the defenders already did in the opposite case. Source: federation page.
- End of game (BEL-6.1): the file drew a game in which both sides reached the target on the same deal. Now the side with the higher score wins, and if they are level play goes on. Source: 2016 rules 10.4.2; federation page.
- First dealer: the file used a high cut. It is now a low cut. Source: 2016 rules 3.1.
- Comparing declarations (BEL-4.1): the text now says how the best declaration is found and that an exact tie cancels all declarations. Source: federation page. Pagat instead gives a tie to the side that spoke first.
- Rule texts BEL-5.3 and BEL-5.4 now say that each side keeps its belote in every case, as the effects already did.
- Sources: both federation texts are listed with the date they were read.

### Differences kept

- Direction. The federation plays, deals and bids anticlockwise, starting at the dealer's right. The file is the mirror image, starting at the dealer's left. No rule changes: every rule that mentions a side (first to speak, first to lead, next dealer) is mirrored with it, and nothing else depends on the direction.
- Deal in packets of three then two. The federation allows two then three as well.
- Agreement on the rest: 32 cards, turned card, two rounds of taking, a throw-in when all pass twice with the deal moving on, the taker receiving the turned card and two more, card orders and values, 162 points with 10 for the last trick, 252 for a capot, the duty to follow suit, to go higher when trump is led, to trump and overtrump an opponent, to play a lower trump when unable to overtrump, and freedom to play anything when partner is winning; tierce 20, fifty, hundred, fours at 200, 150 and 100 with sevens and eights worth nothing; belote 20 kept in every case; a failed contract giving the other side 162 plus both sides' declarations; exact points.
- After a level deal the points set aside go to whichever side wins the next deal: the takers if they make it, the other side if the takers fail. The federation page and Pagat say the winners of the next deal; the 2016 rules speak only of the side that makes the next contract and are silent on a failed one.
- If the next deal is level too, its taker's points are added to those already set aside. No source read covers this case; it is inferred.
- All of the taker's points in a level deal are set aside, a belote included. The 2016 rules give 81 or 91 as the amount, which reads as the whole total.
- Declarations and belote are credited without being announced or shown. The federation requires the announcements, drops a belote that was not announced, and gives the declared points to the other side when a declaration cannot be shown.
- Only the side with the best declaration scores, and it scores all of its declarations. Pagat says so; the federation page was not clear on the second half.
- Target of 1000: the federation only says the target is fixed beforehand and uses 1000 as its example.

### Cannot be expressed yet

- The comparison of declarations lives in the `belote.declarations` helper, which this repository only describes. It must follow BEL-4.1 as now worded, including the exact-tie rule. The helper name does not appear in the engine sources at the time of writing.
- Penalties for misdeals and revokes, and the allowance for a forgotten rebelote: no part of the format covers irregularities.

### Not checked

- Which side deals after a played deal is stated in neither federation text (only the all-pass case is); the file moves the deal on by one seat each time, as Pagat does.
- Whether a card may count in a declaration of each partner's, and the order of two fours of a kind, were not found in the federation page.
