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
