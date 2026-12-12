# Whist (whist.standard)

- Rule source: [Pagat: Whist](https://www.pagat.com/whist/whist.html), read 2026-12-12.
- Mechanic family: `deal`, `trick-play`, `score`.

## Variant choices

- Classic partnership Whist: 13 cards each, the dealer's last card shows the trump suit, one point for each trick above six.
- British scoring by default: game is 5 points and honours are scored. With `target` set to 7 and `honours` off the file plays the American game.

## Inferred or simplified

- A match is one game. Rubbers, and the game values that depend on the loser's score, are not modelled.
- Honours are worked out from the hands as dealt, because the engine cannot hear a claim.
- The first dealer is found by a low cut, as the club code has it (see the assessment below).
- Nothing here has been run. The Parlor engine is not in this repository.

## Official-rules assessment (2026-12-12)

- Official rules: two historical codes, neither with a living governing body. The English club code, "The Laws of Whist", settled by the Arlington and Portland clubs in 1864 (short whist: game of 5 with honours). The American Whist League's Laws of Whist, adopted in 1893 (game of 7, honours not counted). No body publishes or maintains whist laws today.
- Sources compared:
  - https://gutenberg.org/cache/epub/51039/pg51039-images.html, official: the club code as printed in full in Cavendish, "The Laws and Principles of Whist", 18th edition, 1889. Read 2026-12-12 (Laws 1 to 10, 13, 16, 33, 34, 44, 52 to 55).
  - https://www.pagat.com/whist/whist.html, authoritative, not official, read 2026-12-12.
  - https://bicyclecards.com/how-to-play/whist/, authoritative, not official, read 2026-12-12.
- Usable: yes, in our judgment. The 1864 code and the 1889 book are out of copyright and free to read. Pagat (copyright John McLeod) and Bicycle (copyright Bicycle Cards, all rights reserved) are free to read with no sign-up or terms; facts only, our own words.
- Set aside: nothing.

### Other rulesets of this game

- English short whist (club code, 1864): game of 5; one point a trick over six; honours 4 for all four and 2 for three, held between the partners; no honours for a side at 4; tricks count before honours; lowest cut deals with the ace low. The file's defaults follow this code for a single game.
- American whist (American Whist League, 1893): game of 7, honours not counted. Set `target` to 7 and `honours` off. The league's law text itself was not read, see "Not checked"; the two settings rest on Pagat (7 was the American target) and on the history chapter of Foster's Complete Hoyle, 1914 edition (Americans played for tricks alone; the league's code was adopted in 1893).
- Long whist: game of 10 (Pagat). `target` allows it.
- Bicycle gives no target and no honours: the side with more points at the end wins.

### Differences found and fixed

- First dealer. The file cut for high card. Club code Laws 13 and 16: the ace is the lowest card in cutting and the lowest cut deals. Bicycle also has the ace low in drawing for the deal. `setup.firstDealer` is now `lowCut`, a value the schema and the engine already know. Whether the engine counts the ace as low in that cut was not checked.

### Differences kept

- A match is one game. The code plays a rubber, the best of three games, and counts a game as a single, double or treble by the losers' score (Law 8), with two more points for the rubber (Law 9). Not modelled.
- Honours are counted from the hands as dealt. Under the code they must be claimed before the next trump card is turned (Laws 6 and 7).
- The trump card is shown to all at the deal. Under the code it stays on the table until the dealer plays to the first trick (Laws 52 to 55).
- Revoke penalties, which the code scores before tricks (Law 5), are not modelled: the engine does not allow a revoke.
- When the trick winners reach game, the other side's honours are not added. The code scores tricks before honours (Law 5); whether the losers' honours are still written down could matter only for the value of the game, which is not modelled.

### Cannot be expressed yet

- Nothing that the single game needs.

### Not checked

- The American Whist League law text. It is reprinted in Foster's Complete Hoyle (https://gutenberg.org/cache/epub/53881/pg53881-images.html), but only the first part of that book could be read and the laws come later. A second book that might hold them (https://archive.org/stream/whistamericanlea00tris/whistamericanlea00tris_djvu.txt) did not have them in the part that could be read. So the American form is checked against Pagat and Foster's history chapter only, and its cut for deal is unverified.
