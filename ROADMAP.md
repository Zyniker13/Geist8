# Roadmap

Goal: Parlor Rules Lab 0.1.0. It is a reference interpreter that plays any ruleset in Parlor's format with seeded random players. It playtests every catalogue ruleset for faults a static check can't see. It also has a set of schema extension proposals, one mechanic at a time, each with the games it unblocks written as rulesets against the extended schema and playtested.

Fixed choices:
- Python 3.12+ with `uv`, standard library plus `jsonschema` and `pytest` (anything else needs a decision record).
- `scripts/check.sh` runs exactly what CI runs (`ubuntu-latest`).
- All randomness comes from one seeded `random.Random` passed in. No wall-clock time, and the same seed always gives the same game log.
- `inputs/` is a read-only snapshot of the Parlor Catalogue (see `inputs/SOURCE.md`). Never edit it, never edit Zyniker13/Geist3 or Parlor itself, and never change `inputs/schema/ruleset.schema.json`. Findings and proposals are written here; Mahler decides what goes upstream.
- Rules text is written in our own words. Game rules aren't copyrighted, but every rulebook's text is: name a source by link in a note, never copy its wording.

Every milestone below is small and self-contained. Finish one, push it green, and the next can wait. Out of scope: real-time games (Snap, Egyptian Ratscrew, Spit), betting and bluffing games (Truco, Cheat), and the casino pack (Wave C).

## M0: Skeleton and CI
Package `parlorlab`, `scripts/check.sh` (ruff, mypy, pytest, and the snapshot's own checker run against `inputs/`), and `.github/workflows/ci.yml` on `ubuntu-latest`, with actions pinned to SHAs and read-only permissions (`contents: read`).
Done when: `scripts/check.sh` passes locally and on CI.

## M1: Interpreter core
Load a ruleset (and a variant or house overlay applied on top), build the deck, seat the players, deal, and step through phases. Expose `legal_moves(state)` and `apply(state, move)` as pure functions over an immutable state, with a JSON game log.
Done when: unit tests cover the deal, phase changes, and overlays for the four examples in `inputs/examples/`, and replaying a game's log reproduces it exactly.

## M2: Trick-taking, then the other families
Complete the interpreter, one family at a time, in this order:
1. Trick-taking: Hearts, Spades, Euchre, Whist, Oh Hell, Pinochle, Bridge, Skat, Belote, Manille, Briscola, Pitch.
2. Shedding and rummy: Crazy Eights, Rummy, Gin Rummy, Five Hundred Rummy, President, Old Maid, Go Fish.
3. Fishing and capture: Scopa, Cassino.
4. Patience and the rest: Klondike, FreeCell, Spider, Golf, Sevens, Russian Bank, Spite and Malice, War, Beggar-My-Neighbor, Concentration, Durak, Cribbage.

Each family is one commit series. A ruleset the interpreter can't run yet is listed in `docs/SUPPORT.md` with the reason.
Done when: every family's rulesets play 100 seeded random games each to a finish.

## M3: Playtest every ruleset
`parlorlab playtest <file> --games N --seed S` plays N random games and checks, every game:
- it ends within a bound the ruleset implies;
- no player is ever left with no legal move unless the rules say they pass;
- the cards are conserved (no card made or lost);
- the score adds up the way the ruleset says it does;
- every phase and every scoring rule is reached at least once across the run.

Run 1,000 games per ruleset. Write each fault to `findings/<ruleset-id>.md` with the seed, a minimal log, and the rule involved. A finding counts only when its seed reproduces it twice.
Done when: every catalogue ruleset has run and `docs/PLAYTEST.md` lists the results (clean, or the findings).

## M4 and on: One proposal per mechanic
Each milestone takes one mechanic that blocks games in `inputs/docs/COVERAGE.md`, and delivers four things:
- `docs/proposals/NNNN-<mechanic>.md`: the problem, which decision records it unblocks, and the smallest schema change that expresses it, with the alternatives considered.
- `schema/proposed/NNNN-<mechanic>.schema.json`: the base schema plus only that change.
- Interpreter support for the change.
- The unblocked games as rulesets under `proposed-rulesets/NNNN/`, valid against that schema, each with a note in `docs/notes/<id>.md` naming its rule source by link.

Each milestone is done when those rulesets pass the snapshot's checker (pointed at the proposed schema) and a 1,000-game playtest.

Order (games from the blocked records):
- M4: Jokers and wild cards. Five Hundred, Hand and Foot, Contract Rummy, Kalooki, Canasta, Bid Whist (0021, 0028–0030, 0042, 0043).
- M5: Card-based partnerships. Sheepshead, Doppelkopf, Klabberjass (0005, 0018).
- M6: Declarer choices after the bid. Bavarian Schafkopf, Napoleon (0004, 0020).
- M7: Forced overtake and overtrump, and closing the stock. Tute, Schnapsen, Sixty-Six (0011, 0016).
- M8: Out-of-turn auction actions. Coinche (0006).
- M9: Tarot decks and two-phase play. French Tarot, Königrufen, Dreiertarock (0015, 0044).
- M10: Fractional scoring. Tressette (0017).
- M11: Whatever remains in `COVERAGE.md` that is in scope, one mechanic per milestone, in the order of how many games each unblocks.

## Last: 0.1.0
`docs/SUMMARY.md` gives, for each proposal, the games it unblocks, the schema change in one paragraph, and the playtest results. `CHANGELOG.md`, and tag `v0.1.0`.
Done when: the tag is pushed with CI green. Then list "Review the proposals for Parlor" under Needs the Maintainer.

## 0.2.0: The rest of the in-scope catalogue
Added 2026-12-07. The numbers in parentheses are the catalogue's decision records under `inputs/docs/decisions/`. Version 0.1.0 stopped with about thirty in-scope games still blocked in `inputs/docs/COVERAGE.md`, and M11 ("whatever remains, one mechanic per milestone") still applies to them. Each milestone below delivers the same four things as M4 and on (proposal, proposed schema if any, interpreter support, rulesets with notes). Each is done when its rulesets pass the snapshot's checker and a 1,000-game playtest. If a milestone needs no schema change, its proposal and a decision record say so, as 0011 and 0017 did. If a game stays blocked after an honest try, write a decision record saying exactly which rule can't be expressed and why, and go on to the next milestone.

- **M13: Patience profiles** (0038; Pyramid, Golf, Canfield, Yukon, Forty Thieves, Accordion, Baker's Dozen, Gaps, La Belle Lucie, Aces Up). The blocker is choosing a profile, not a mechanic. The lab may propose one: for each game, choose the most widely documented standard form, and name its sources by link in `docs/notes/<id>.md` together with the common variants left out. Record the choice in `docs/proposals/0038-patience-profiles.md`, then build each game in the style of the snapshot's Klondike, FreeCell and Spider. A solitaire playtest is clean when every game ends in a win or a position with no legal move, never in an error or a loop.
- **M14: Tarot completion** (0015, 0044; French Tarot, Königrufen, Dreiertarock). The tarot deck already shipped in M9. What remains is two-phase play with table collection, the Excuse and its penalty shift, contracts, and bouts with their scoring. Take them one mechanic per step, each with its tests, until the three games play.
- **M15: Numeric bids** (catalogue 0022, Bid Euchre; this repository's investigation is `docs/decisions/0023-bid-euchre-investigation.md`). Propose a DSL idiom for a bid that is an integer trick count plus a suit, chosen by the bidder. Check Pedro / Cinch (catalogue 0023) and Preferans (catalogue 0024) for the same need, and include them if it fits.
- **M16 and on: one mechanic per milestone,** in the order of how many games each unblocks, then catalogue order: Klaverjassen roem (0007), Schieber Jass push (0008), Brisca mid-trick exchange and arrastre (0009), Escoba complement capture (0010), Piquet repique and pique (0013), Bezique meld reuse (0014), Écarté proposal exchange (0019), Pedro purge and replenish (0023), Preferans whist round (0024), Ninety-Nine premium round (0025), Ninety-Nine adding (0026), Thirty-One knock and lives (0027), Chinchón run of seven (0031), Michigan three-part session (0037).
- **Maintainer decision, 2026-12-08 (Mahler): every proposal in `docs/proposals/` is approved for this lab.** A proposal is never a reason to stop or wait. Write it, then build it: proposed schema, interpreter support with tests, rulesets with notes, and a 1,000-game playtest. Whether Parlor adopts a proposal is a separate decision on Parlor's side and does not block anything here, including the `v0.2.0` tag. A milestone that ends with a proposal and no code is not done. Corrections to the 2026-12-07/08 work:
  - M13: decision 0038's "single suit-agnostic foundation" reading is wrong. Yukon and La Belle Lucie build up four foundations by suit from the Ace, Canfield builds four foundations by suit from a random starting rank and wraps King to Ace, and Gaps (Montana) has no foundation at all (cards move into gaps by suit and sequence). Pyramid and Aces Up use a discard pile, not a foundation. Pagat has no per-game pages for these games, so cite other published rules by link instead (for example the games' Wikipedia articles and their cited books). Where `solitaire.turn` can't express a layout, add the mechanism to the interpreter with tests, as M4 to M8 did; don't record a game as blocked for that.
  - M13's three shipped rulesets are not the real games and must be redone: Golf has seven columns of five, no foundations, and plays one card up or down onto a single waste pile (no wrap); Baker's Dozen deals thirteen columns of four with Kings moved to the bottom, builds down regardless of suit, and has no stock; Forty Thieves deals ten columns of four from two decks and builds down by suit, one card at a time. A playtest where no game ends in a win or a dead position (Golf's 0/1000 under the move bound) is not clean.
  - Several M16 blockers are mechanics M6 and M7 already shipped: check `follow.mode` overtake/beatLed and `closeStock` (Bezique's forced win after the close, Écarté's forced overtake) and `rotateTo` (Schieber's push) before writing new schema. For Bid Euchre, try a Napoleon-style count ladder plus the declarer naming trump after the auction before adding `auction.numericBid`.
  - M14 and M15: build the mechanics, not only proposals. Ship Bid Euchre with the simplest idiom that plays it (`auction.numericBid` is approved if the existing ones can't).
  - M16 and on: implement each proposal in the listed order. A decision record that a game stays blocked needs a real attempt (code and tests that show exactly which rule fails), not only a written argument.
- **Maintainer decision, 2026-12-10 (Mahler): the tarot Cavalier's rank token is `N`** (for kNight). Add a `tarot-56` base deck whose ordinary suits have 14 ranks in the ladder 1 (written `A`), 2 to 10, `J`, `N`, `Q`, `K`, extend `CARD_ID_RE` to accept `N` as a rank, and make the strength path honor the tarot ladder the way `climbing._rank_higher` reads a declared order. Record it as a decision with tests, then finish the M14 rulesets (French Tarot, Königrufen, Dreiertarock) with notes and 1,000-game playtests. The Cavalier blocker no longer needs the maintainer.
- Still out of scope: real-time games, betting and bluffing games (now including Mus, 0012), Newmarket (0036), and the casino pack.

## Last: 0.2.0
`docs/SUMMARY.md` updated for every new proposal, `CHANGELOG.md`, and tag `v0.2.0`.
Done when: the tag is pushed with CI green. Then update "Review the proposals for Parlor" under Needs the Maintainer with the new proposals.

## 0.3.0: The last four blocked games, and an honest record
Added 2026-12-11, after 0.2.0 shipped. The 2026-12-08 maintainer decision still applies: every proposal is approved for this lab, so build the mechanic, don't only describe it. Four in-scope games are still blocked: Brisca (0009), Piquet (0013), Preferans (0024), and Michigan (0037). Each milestone below starts with a blocker test that fails for exactly the rule the game needs, then builds the mechanic until that test passes, then ships the game with the same four things as M4 and on (proposal, proposed schema if any, interpreter support with tests, and rulesets with notes) and a 1,000-game playtest.

- **M17: Make the record true.** Version 0.2.0 left the docs contradicting the code. `docs/SUMMARY.md` still says, under 0015, that the tarot games stay blocked and "No rulesets landed", and its Coverage section appears twice with different counts (13 and 38 proposed rulesets). `STATUS.md` still lists Chinchón, Thirty-One, Ninety-Nine, Bezique, Pedro, Bid Euchre, and others as blocked after they shipped. `findings/` keeps old Markdown findings (for example `french-tarot.standard.md`, "takerPoints left numeric domain") that the current summaries show as clean. Fix all of it, and stop it from happening again: generate the Coverage numbers and the shipped and blocked lists in `SUMMARY.md` from the rulesets and the playtest summaries with a script, run that script in `scripts/check.sh` so a hand-edited count that disagrees fails the build, and have the playtest delete a ruleset's old `findings/<id>.md` when a run comes back clean. Move old STATUS lines to `docs/LOG.md`.
  Done when: check.sh fails on a planted wrong count, passes on the real one, and no file in `docs/`, `findings/`, or `STATUS.md` calls a shipped game blocked.
- **M18: Brisca (0009).** Add an out-of-turn action during trick play: a seat may act when the ruleset's condition holds, not only on its own turn. Use it for the seven-of-trumps exchange mid-trick (the `where()` selector from 0.2.0 already moves the card) and for the arrastre's forced play once the stock is gone.
- **M19: Piquet (0013).** Add the event-ordering primitive that decision 0051 says the DSL lacks: a running per-deal record of when each seat's score crossed a threshold, readable by a score rule, so "reached 30 before the opponent scored anything" is an expression. Ship Piquet with the declarations, repique, pique, and capot.
- **M20: Preferans (0024).** Let one seat control two hands (play in the light), by extending the `dummy` spec from one exposed seat to a list of seats a controller plays, and add per-trick payments between seats so the pool, dump, and whist ledger can be kept as play goes. Ship Preferans with the whist round, the light play, and the three-part ledger.
- **M21: Michigan (0037).** Build the session wrapper that `tests/test_michigan_session_blocker.py` describes: a top-level ruleset that names several games in order and combines their results. Turn the blocker test into a passing test, and ship Michigan.
- **M22: Bidding players for the naive-bidding exceptions.** Pedro, Oh Hell, and Contract Bridge are documented exceptions, because a uniformly random bidder overbids and the match never reaches its target, so their playtests can't check that a game finishes. Add a seeded heuristic bidder (it bids from a count of its high cards and trumps, still seeded and deterministic) as a playtest option, and run the three games with it until each finishes at least 950 of 1,000 games with no findings. Keep the random player as the default for every other check.
- If a milestone's mechanic still can't be built after a real attempt, the game stays blocked only with its blocker test committed and failing for the exact rule, a decision record saying what was tried, and the rest of the game shipped where it can be. Then go on to the next milestone.
- Still out of scope: real-time games; games of betting or bluffing (Mus, Truco, and Cheat); Newmarket (0036); and the casino pack.

## Last: 0.3.0
`docs/SUMMARY.md` (generated), `CHANGELOG.md`, and tag `v0.3.0`.
Done when: the tag is pushed with CI green, every in-scope game in `inputs/docs/COVERAGE.md` either plays or has a committed failing blocker test, and "Review the proposals for Parlor" under Needs the Maintainer lists the new proposals.

## 0.4.0: Playtests that finish
Added 2026-12-12, after 0.3.0 shipped. Every in-scope game now plays, but five rulesets still can't show that a match finishes, so the playtest can't check that their scoring reaches its target:
- Michigan finishes 978 of 1,000 games. Seed 3 and 21 other seeds hit the 20,000-move end bound (`findings/michigan.standard.summary.json`).
- Pedro, Oh Hell, Contract Bridge, and Preferans are documented exceptions that finish 0 games. Decision 0068 showed why: the M22 heuristic bidder names makeable contracts, but random card play never makes them. The limit is the play, not the bid.

- **M23: Michigan's end bound.** Replay seed 3 and the other unfinished seeds. Find out whether the session loops (a part that never ends, or a turn that never advances) or whether 20,000 moves is simply below what a three-part session needs. Then fix the cause. If the bound is too low, derive it from the ruleset (each part's own bound, summed) rather than raising a constant. Add a test for the seed that failed.
  Done when: Michigan finishes 1,000 of 1,000 games with no findings.
- **M24: A heuristic play policy for contract games.** Add a seeded, deterministic card-play policy as a playtest option beside `--heuristic`. The declarer's side plays to make its contract, and the defenders play to set it. When a seat still needs tricks, it plays the lowest card that wins the trick so far, and otherwise the lowest card it holds, following the ruleset's legal moves only. Keep the random player as the default for every other check, and keep both policies pure functions of the visible state and the seed.
  Done when: with the heuristic bid and play, Pedro, Oh Hell, Contract Bridge, and Preferans each finish at least 950 of 1,000 games with no findings, every phase and scoring rule is reached at least once, and `docs/SUPPORT.md` has no documented finish-rate exceptions left. If one game still can't reach 950 after a real attempt, record why in a decision with the measured rate and the exact rule that stops it, and go on.

## Last: 0.4.0
`docs/SUMMARY.md` (generated), `CHANGELOG.md`, and tag `v0.4.0`.
Done when: the tag is pushed with CI green.

## Research R1: A modular game engine for user-made games
Added 2026-12-12 at Mahler's request, to do after `v0.4.0` is tagged. This is research, not a build: no app code and no new mechanics. Mahler asked whether Parlor could have a card-game engine that loads modular game files, so users can add their own games or tweak existing ones, and he expects it to be a large undertaking that needs a lot of testing. This lab already is a small version of that: a data-driven interpreter, a ruleset schema, overlays, and a playtester. Start from what the lab has learned, and measure rather than guess.

Write `docs/research/modular-game-engine.md` and answer, with evidence from this repository:
1. **What the lab already proves.** How much of the in-scope catalogue the current ruleset format and interpreter express without game-specific code, and which games needed new interpreter mechanics (list them from the proposals and decisions). Count how many mechanics each later game added, to show whether the format is converging or still growing.
2. **Authoring.** Who could write a game file: a hobbyist, a careful power user, or only a developer? Judge the current format against that, and say what an editor, templates, or a "tweak an existing game" path (overlays) would need. Overlays are the likely first step; say how far they go.
3. **Safety and limits.** A user file must never run code, hang, or exhaust memory. Say what the interpreter already bounds (move limits, expression evaluation) and what a hostile or broken file could still do. Include App Store Review Guideline 2.5.2 (downloaded code) and how data-only rulesets stand under it; cite the guideline text and say plainly where you are unsure.
4. **Testing a game nobody on the team wrote.** What automatic checks could tell a user their game is broken before they play it: schema validation, static checks (unreachable phases, scoring that can't reach the target), seeded playtests with finish rates and findings, and the heuristic players. Estimate the run time of a check on a phone, and what can't be checked automatically.
5. **The engine in the app.** Port the interpreter to Swift, or embed it? Compare the two on correctness (one conformance suite shared by both), size, speed, and upkeep. Propose how the lab's rulesets and playtest results would become the app engine's conformance suite.
6. **Versioning and sharing.** Format versions, migrations, what happens to a user's game when the engine changes, and how games would be shared or imported.
7. **Recommendation.** Viable or not, and in what form: for example overlays only, then a curated format, then full user games. Give phases with rough sizes, the test burden of each, the main risks, and what Mahler or Parlor would have to decide.

Done when: the file is committed with CI green, each section cites the repository files, decisions, and playtest numbers it relies on, and "Review the modular engine research" is under Needs the Maintainer in `STATUS.md`.
## A1: Assess the lab against the catalogue's audit
Added 2026-12-12, to do after Research R1. The Parlor Catalogue was audited on 2026-12-12: 27 rulesets were rewritten because they didn't match their games, every ruleset file was then compared with official rules or two independent sources, and 27 issues were opened. The audited catalogue is in `inputs-audit-20261212/`, with those issues under its `issues/` folder. Everything this lab has shipped was built and playtested against the older snapshot in `inputs/`, so its results describe the old rules.

- **A1.1: Move onto the audited catalogue.** Point the lab at `inputs-audit-20261212/` (one setting, not a path edited in many files), run every test and every playtest, and record each failure by cause: the ruleset changed on purpose (the audit fixed it), the lab's interpreter is wrong, or the new ruleset uses a mechanic the lab doesn't have. When the suite and the playtests pass against the new snapshot, delete `inputs/`, rename the new folder to `inputs/`, and update `SOURCE.md`.
  Done when: CI is green on the audited catalogue alone.
- **A1.2: Assess every open issue.** For each file in `issues/`, say whether the audited rulesets already fix it, whether it is still open, or whether the issue itself is wrong, with the file, rule, and playtest evidence. Then go through `docs/OFFICIAL-RULES.md` and each note's "Official-rules assessment" section: play every listed fix in the lab, and check every "difference kept" and every "could not be checked" item against the lab's own playtest results. Write it all to `docs/AUDIT-ASSESSMENT.md`, one section per game and one table of every issue with its verdict.
  Done when: every issue and every game has a verdict backed by evidence, and the issues that the lab can't settle are under Needs the Maintainer.
- **A1.3: Plan what's left.** From the assessment, add the next version's section to this file: the games and mechanics to fix, in order, each with a test that fails first. Then build it.

## Last: A1
`docs/AUDIT-ASSESSMENT.md` and the new roadmap section, committed with CI green.
