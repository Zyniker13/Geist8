# Russian Bank (russian-bank.standard)

- Rule source: [Pagat: Russian Bank](https://www.pagat.com/patience/crapette.html), read 2026-12-12.
- Mechanic family: `deal`, `turn-play`, `score`.

## Variant choices

- The basic game: no play from your own waste pile, loading on the opponent's reserve and waste pile only, 30 points for going out, a target with a default of 300, which the rule page gives as an example.

## Inferred or simplified

- The two packs are dealt as one double pack of 104 cards. At the table each player has their own pack; this changes nothing in play, because a card's owner never matters after the deal.
- The compulsory moves are enforced by what the engine allows, so the call of "Stop!" for a mistake has no place here.
- A tie for the first turn goes to the player on the dealer's left. The rule page breaks it by comparing house cards.
- The opponent's right to send a card from your waste pile to a foundation before their own turn is left out.
- A stalemate is recognised when enough turns in a row have ended without a card being played for both players to have gone through their whole hand and waste pile. The rule pages do not say how a stalemate is established.
- A new zone visibility, `top`, shows only the top card of the reserve.
- Nothing here has been run. The Parlor engine is not in this repository.

## Official-rules assessment (2026-12-12)

- Official rules: None. No governing body publishes rules for this game. A search under both names, Russian Bank and Crapette, found no federation or association, in France or elsewhere.
- Sources compared (authoritative, not official, read 2026-12-12):
  - [Pagat: Russian Bank (Crapette)](https://www.pagat.com/patience/crapette.html); marked © John McLeod 2003, 2013, 2021.
  - [Denexa Games: Russian Bank (Crapette)](https://www.denexa.com/?p=8354), a card maker's rules page; marked © 2012-2026 Denexa Games, all rights reserved.
  - [Wikipedia: Russian bank (card game)](https://en.wikipedia.org/wiki/Russian_bank_(card_game)), read for history and for whether a governing body exists; it gives no scoring.
- Usable: yes, in our judgment. Each page is read freely on its publisher's own site with no sign-up, payment or terms to accept. Only facts were compared.
- Set aside: nothing.

### Other rulesets of this game

- The basic game of Pagat and the game Denexa describes are the same: a reserve of 13, four houses each, a hand of 35, the lower reserve card plays first, houses built down in alternating colours one card at a time, loading in suit one rank up or down on the opponent's reserve and waste pile, 30 for going out, 2 for each reserve card and 1 for each other card. Our file follows this.
- Pagat lists forms that differ: the top of your own waste pile is available; a reserve of 11 or 12; other ways to choose who starts; stricter and looser orders of compulsory moves; houses that start with a face-down card; a whole reserve face down; runs moved as a unit; a one-pack game and a three-player game. None of these is our file.
- A 1920s book on the game by R. F. Foster, of which [one page](https://en.wikisource.org/wiki/Page:Foster%27s_Russian_bank;_a_card_game_for_two_players_(second_edition).djvu/26) was read, gives each player a hand of 36, which is the 12-card reserve Pagat lists as a variation.
- Wikipedia describes a game in which the waste pile may be shuffled when it is turned over and the players cut for the first turn. Our file follows Pagat and Denexa: no shuffle, and the lower reserve card starts.

### Differences found and fixed

- RB-6.2, the blocked game: both sources say a blocked game is scored when neither player can play. The file ended such a game only when both players had no hand and no waste pile left, so a game blocked with cards still in hand would have gone on for ever. The count of idle turns now also rises each time a turn ends with a card put on the waste pile, falls to nothing only when a card is played, and the game ends when it reaches twice the larger hand-and-waste count plus two. The rule text says so.
- The source list now names the pages that were read; the version is 2.0.1.

### Differences kept

- A tie for the first turn goes to the player on the dealer's left. Pagat breaks it by comparing house cards; the houses here belong to no one.
- The call of "Stop!" is left out, because the engine offers only legal moves in the right order.
- The opponent's right to send a card from your waste pile to a foundation is left out.
- The two packs are dealt as one double pack.
- A space may be filled by any available card and must be filled before a hand card is turned while the reserve lasts. Both sources word the duty as filling from the reserve; the effect is the same, because a space cannot be left open.
- The target of 300 is an option; both sources give 300 only as an example.
- The length of the idle count that ends a blocked game is our own reading. The sources say only that the game is blocked when neither player can play.

### Cannot be expressed yet

Nothing.

### Not checked

- Foster's book on Wikisource: only one page of the rules could be read. Three other pages of the transcription did not open (the site answered that the address was not found), so its laws and scoring were not compared.
