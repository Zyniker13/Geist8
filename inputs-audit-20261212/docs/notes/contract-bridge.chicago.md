# Contract Bridge, Chicago (contract-bridge.chicago)

- Overlay on `contract-bridge.rubber`. Rule sources: Appendix 4 of the Laws of Rubber Bridge and the Chicago section of [Pagat: Contract Bridge](https://www.pagat.com/auctionwhist/bridge.html#chicago).
- This file is a copy of a reference file from the engine's plan.

## Official-rules assessment (2026-12-12)

- Official rules: American Contract Bridge League, Laws of Rubber Bridge 2014, Appendix 4, "Chicago or Four-Deal Bridge". The book says its appendices are not part of the Laws themselves; the appendix is the league's published form of the game and the rubber laws apply except where it changes them.
- Sources compared:
  - https://cdn.acbl.org/wp-content/uploads/2015/02/Laws-of-Rubber-Bridge.pdf, official, read 2026-12-12 (Appendix 4, sections A to H).
  - https://www.pagat.com/auctionwhist/bridge.html#chicago, authoritative, not official, read 2026-12-12.
- Usable: yes, in our judgment. Free to read on the league's site with no sign-up, payment or terms. Copyright 2014, all rights reserved; facts only, our own words.
- Set aside: Chicago with Russian scoring (Pagat), which needs a table of expected scores by high-card points. Not attempted.

### Other rulesets of this game

- Appendix 4 form (official): four deals; vulnerable nobody, dealer's side, dealer's side, everybody; game 300 or 500 at once; part-scores carry until a game; 100 for a part-score made on the fourth deal. The overlay now follows this.
- Pagat's main description: the same, except that on the second and third deals the side that is not dealing is vulnerable. Pagat calls this the modern practice and the dealer's-side schedule the original one. The appendix allows the switch by agreement.
- Chicago with duplicate scoring (Pagat): every deal scored on its own, 300 or 500 for a game and 50 for a part-score on any deal, nothing carried forward. The overlay's effects used to score this way while its rule sentence described the Appendix 4 form.

### Differences found and fixed

- Vulnerability. The table was indexed by deal number and by side, so it gave the first side on the second deal and the other side on the third whoever dealt. With North dealing first that is the non-dealer's side; with East or West dealing first it is the dealer's side; and the first dealer is found by a cut. Its comment called it the dealer's side. It is now worked out from the dealer: neither side on deal 1, the dealer's side on deals 2 and 3, both on deal 4 (Appendix 4, section C). New rule BRG-C.2.
- Scoring. The effects added a game or part-score premium to every deal (the engine helper's `chicago` mode: 300 or 500 for a game, 50 for a part-score) and carried nothing forward, while rule BRG-C.1 said part-scores carry and a premium comes on the fourth deal. The effects now follow sections D and F: trick points go below the line and carry; a side that reaches 100 scores 300, or 500 if vulnerable on that deal, and both sides' part-scores stop counting; a part-score made on the fourth deal that does not complete a game scores 100; after the fourth deal everything is totalled. New rule BRG-C.3.
- Honors. The effects dropped the honors bonus. The appendix keeps the rubber laws where it does not change them, so honors score as in rubber, under the base `honors` option.
- Passed-out deal. The overlay made the score phase run on every deal, so a deal with no contract would have been counted as one of the four, or failed. Section B: a passed-out deal is dealt again by the same dealer and does not count. The overlay no longer changes the base condition, so only played deals are scored and counted.
- The base rule about the rubber of two games and its bonus (BRG-5.5) is removed by the overlay. Appendix 4 has no rubber bonus.
- Rule BRG-C.1 rewritten; version raised to 1.0.1. The overlay still extends `contract-bridge.rubber@^1.0`, which matches base version 1.0.1.

### Differences kept

- Default vulnerability on deals 2 and 3 is the dealer's side, the appendix default. Pagat describes the opposite as the usual modern game. There is no option for it; adding one is a decision for the maintainer.
- One round of four deals is the whole match. Rounding the result to the nearest hundred and the rule against the same partners twice running (section H) are optional customs and are left out.
- A fifth deal dealt by mistake, and a round left unfinished (section B), cannot arise.

### Cannot be expressed yet

- Nothing.

### Not checked

- Nothing for this form. Nothing here has been run: the engine is not in this repository.

### For the engine

- The engine's reference copy of this overlay was identical to the catalogue copy before these fixes and needs all of them.
- The overlay now asks `bridge.score` for the `rubber` mode and applies the game and fourth-deal premiums itself. The helper's `chicago` mode scores a premium on every deal, which is Chicago with duplicate scoring, not the Appendix 4 game.
- The overlay uses `dealer` inside a definition, a `remove` patch on `/rules/byId/BRG-5.5`, and `else` on an `if` effect. Each appears elsewhere in the catalogue or its checker; none was run.
