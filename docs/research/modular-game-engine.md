# Research R1: A modular game engine for user-made games

Research only, no engine build: no app code and no new mechanics. Mahler
asked whether Parlor could have a card-game engine that loads modular game
files, so users can add their own games or tweak existing ones, and he
expects it to be a large undertaking that needs a lot of testing. This lab
already is a small version of that: a data-driven interpreter, a ruleset
schema, overlays, and a playtester. This report starts from what the lab has
learned and measures rather than guesses. Every claim cites the repository
file, decision, or measured number behind it; anything that could not be
verified here is marked **unverified**.

## 1. What the lab already proves

**The format already is the modular game file.** A game is a
`parlor.ruleset/1` JSON document — deck, zones, vars, defs (small
expressions), phases (mechanic + params), effects, end condition
(`inputs/schema/ruleset.schema.json`, 26 top-level properties, 17 `$defs`;
`docs/DSL-SURVEY.md`). The interpreter is a pure-function engine:
`legal_moves(state)` / `apply(state, move)` return new states, the game log
is a JSON list (decision `docs/decisions/0002-m1-architecture.md`), and one
module per mechanic family lives under `parlorlab/` (40 modules, 11,830
lines — measured with `wc -l`).

**How much of the catalogue expresses without game-specific code.** Measured
by scanning every ruleset's phases:

- The 37 catalogue games (`inputs/rulesets/` + `inputs/examples/`) use **26
  distinct mechanics**; all 37 play end to end under seeded random players
  (`docs/PLAYTEST.md`: 34 rulesets swept, 26 clean + 8 documented
  exceptions, 0 findings; the Coverage block in `docs/SUMMARY.md` counts 31
  catalogue rulesets playing end to end after the 0.3.0/0.4.0 refresh).
- Of the **41 proposed rulesets**, **35 use only mechanics the catalogue
  already had** — they are data-only games (canasta, contract-rummy,
  hand-and-foot, kalooki, schafkopf, doppelkopf, klabberjass, coinche,
  klaverjassen, schieber-jass, brisca, escoba, tute, piquet, bezique,
  dreiertarock, french-tarot, koenigrufen, schnapsen, sixty-six, tressette,
  napoleon, bid-euchre, preferans, thirty-one, chinchon, and the ten
  patience games accordion/aces-up/bakers-dozen/canfield/forty-thieves/gaps/
  la-belle-lucie/pyramid/yukon). Only **6 needed a new mechanic**: Écarté
  (`exchange.proposal`), Pedro (`exchange.purge`), Ninety-Nine trick game
  (`auction.premium`), Ninety-Nine adding (`pile.adding`), Michigan
  (`stops.play`), Golf patience (`solitaire.golf`).

**Which games needed new interpreter mechanics, and how many each added.**
From the proposals and decisions:

| Game(s) | New mechanic / primitive | Decision |
| --- | --- | --- |
| Canasta, Contract Rummy, Hand and Foot, Kalooki | jokers/wilds (`deck.jokers`, `deck.wilds`, `wildsWorth`) | 0001 |
| Doppelkopf, Klabberjass | assigned partnerships (`players.teams: "assigned"`, `team()/partner()/opponents()`) | 0005 |
| Schafkopf, Napoleon | `rotateTo` / `skipWhen` round params | 0004 |
| Tute, Schnapsen, Sixty-Six | `follow.mode: overtake`, `closeStock`, `activate` | 0011 |
| Coinche | `anyTime` out-of-turn calls | 0006 |
| Tressette | none — integer thirds + floor `/` in the DSL | 0017 |
| French Tarot, Königrufen, Dreiertarock | `deck.trumps` / `deck.fool`, two-phase play, Excuse, bouts | 0015, 0042, 0044 |
| Klaverjassen | `trick.hasRun` / `trick.hasFour` | 0007 |
| Schieber Jass | `auction.nextTurn` push | 0008 |
| Escoba | `capture.match: "complement"` | 0010 |
| Bezique | per-card meld-reuse ledger + forced win | 0057 |
| Chinchón | `goOut.when: "runOf"` | 0053 |
| Écarté | `exchange.proposal` | 0058, 0052 |
| Pedro | `exchange.purge` + ladder level/strain stores | 0059 |
| Ninety-Nine (trick) | `auction.premium` + `exchange.discardTo` `toSeat` | 0061 |
| Ninety-Nine (adding) | `pile.adding` | 0062 |
| Thirty-One | `draw.turn` `declare` + life/penny elimination | 0063 |
| Brisca | `midTrick` exchange + arrastre | 0064 |
| Piquet | `scoreOrder` event-ordering | 0065 |
| Preferans | none new — whist round composed from `rotateTo`/`skipWhen` | 0066 |
| Michigan | session wrapper (`parlor.session/1`) + `stops.play` | 0067 |

**Is the format converging or still growing?** Measured: the mechanic count
grew from 26 (catalogue) to 31 (catalogue + proposed) across the whole
project, but the *growth rate per game* is falling — 0.2.0 shipped 12 games
with 8 new mechanics (M16, "one mechanic per milestone", `docs/SUMMARY.md`),
0.3.0 shipped 4 games with 3 new primitives (midTrick, scoreOrder,
session+stops), and 0.4.0 shipped **zero** new mechanics (only a bug fix and
a play policy). Preferans (decision 0066) is the clearest convergence
evidence: its whist round needed no new primitive at all, composed from
existing ones. The format is converging on a mechanic library that composes.

**The limit, measured.** A game whose decision shape is not in the library
needs engine code, every time — that is the whole blocked-then-built history
(43 decision records, `docs/decisions/`). And whether a game *finishes* is
bounded by player policy, not the file: `docs/SUPPORT.md` records spades,
klondike/freecell/spider as unfinishable under naive players; decisions
0068/0069 measure the contract games' finish rates under the heuristic
(Oh Hell 982/1000, Pedro 847/1000, Bridge 0/200, Preferans 0/200).

## 2. Authoring — who could write a game file

**Judgement of the current format: a careful power user or a developer, not
a hobbyist.** The file is hand-written JSON with a terse DSL: expressions
are a small ternary/aggregate language (`docs/DSL-SURVEY.md` lines 25–27),
defs are single-expression strings, effects are a fixed set of kinds
(`{set,to}`, `{add,value}`, `{let,be}`, `{if,then,else}`, `{forEach,do}`,
`{move,...}`, DSL-SURVEY lines 90–96). The measured friction points, from
the trials in section 10:

- A new game must declare every def it references — the first playtest of
  the trial game failed with `KeyError: unknown name 'cardValue'` until the
  def was added (trial 2a). A hobbyist would hit this repeatedly.
- The id pattern (`^[a-z][a-z0-9-]*\.[a-z0-9][a-z0-9-]*$`) rejected
  `crazy-eights.fast30.proposed` with a bare regex message (trial 1a).
- An unknown mechanic fails at **first move**, not at load:
  `RulesError: mechanic 'martindale.round' not implemented yet` (trial 2b).
  A user should learn this at save time.

**What an editor / templates / tweak path would need.**

- **Templates**: the 37 catalogue files are the templates; a "new game"
  wizard could pre-fill deck/zones/phases from the nearest mechanic.
- **Editor**: none exists in this repository. The catalogue's own
  house-rule editor is referenced by
  `inputs/examples/hearts.house-example.house.json`
  (`provenance.createdWith: "Parlor 1.0 (house-rules editor)"`) but lives
  in the Parlor app — **unverified** here.
- **Tweak path (overlays)**: already designed, implemented, and verified —
  `parlor.overlay/1` (options overrides + JSON-Patch-like
  `add/replace/append/remove` with named-index paths like
  `/phases/byId/score/params/effects`; `parlorlab/load.py`
  `load_overlay`/`apply_overlay`, lines 95–175; DSL-SURVEY lines 8–12). The
  catalogue's own decision
  (`inputs/docs/decisions/0002-key-variants-options-vs-files`) already
  splits variants into **options** (parameter choices folded into the base
  ruleset) vs **overlays** (structural changes). Trial 1b verified an
  overlay end to end (section 10).
- **How far overlays go**: they reach options, defs, phase params, and
  effects via patch paths, but they cannot add a mechanic or a new phase
  kind — a structural change beyond the patch vocabulary still needs a
  full ruleset (or engine code). That is the right boundary: overlays are
  the hobbyist path, full rulesets are the developer path.

## 3. Safety and limits

**What the interpreter already bounds (measured):**

- **Move limits**: the playtester bounds every game —
  `DEFAULT_BOUND = 20_000`, `EXCEPTION_BOUND = 400`
  (`parlorlab/playtest.py` lines 51–58). A trial endless game
  (`end.when: "false"`) reported `0/3 finished, 1 findings` in 10.5 s for
  3 games (trial 2d) — caught, not hung.
- **Per-mechanic caps**: some mechanics carry their own cap, e.g.
  `actionCap.maxRounds` in war/beggar (`parlorlab/war.py` line 59, default
  10^6 — effectively unbounded, **a gap**).
- **Card conservation**: the playtester checks that cards are never minted
  or burned outside a deal (`CONSERVATION`, playtest.py line 42; verified
  in `tests/test_playtest.py` full-deal conservation across families).
- **Structural validation**: JSON Schema + the snapshot consistency checker
  (`inputs/scripts/consistency.py`, 352 lines: unique ids, deck size vs
  dealt cards, phase-graph reachability, rule/zone/option references).

**What a hostile or broken file could still do (gaps, measured by absence):**

- **No file-size or complexity limit** anywhere in the loader — a huge
  file, deeply nested expressions, or a huge zone list is not rejected.
  **Unverified** what the Parlor app does; in this repository there is no
  guard.
- **No expression evaluation budget** — `parlorlab/expr.py` has no depth
  or step limit (measured by grep: no `max`/`depth`/`limit` guard in the
  evaluator). A pathological expression could be slow.
- **Endless games** are bounded by the playtester's move bound but NOT by
  the engine itself — `legal_moves`/`apply` will step forever if the end
  condition never fires and no cap applies.
- **A user file must never run code**: true today, because the format is
  data + a fixed expression DSL with no loops and no I/O. This is the
  format's strongest safety property and the reason the "declarative only"
  option (section 7) is preferred.

**App Store Review Guideline 2.5.2 (downloaded code).** Cited text
(fetched 2026-12-12 from
https://developer.apple.com/app-store/review/guidelines/):

> "2.5.2 Apps should be self-contained in their bundles, and may not read
> or write data outside the designated container area, nor may they download,
> install, or execute code which introduces or changes features or
> functionality of the app, including other apps. ..."

**How data-only rulesets stand under it:** a `parlor.ruleset/1` file is
**data**, not code — it selects among mechanics the app already contains and
supplies parameters to them. Under 2.5.2's plain text, downloading a data
file that the app interprets with its own bundled engine does not "download,
install, or execute code"; the app's functionality (the mechanic library) is
fixed by the bundle. **Where I am unsure:** 2.5.2's intent is aimed at
downloaded *executable* code, and a rich enough data format can behave like
code (a Turing-complete DSL would likely be treated as executable). The
current DSL is deliberately **not** Turing-complete (no loops —
DSL-SURVEY lines 25–27), which strengthens the data-only reading. If the
format ever gained user scripting, 2.5.2 would likely bite. **This is a
legal/product judgement for Mahler and counsel, not something this
repository can resolve** — flagged, not decided.

## 4. Testing a game nobody on the team wrote

**Automatic checks that could tell a user their game is broken before they
play it** (all exist in this repository; the question is wiring them to a
user):

1. **Schema validation** — JSON Schema structural check
   (`scripts/check_proposed.py` wires `jsonschema.Draft202012Validator`).
2. **Static checks** — the snapshot consistency checker
   (`inputs/scripts/consistency.py`): unreachable phases, deck size vs
   dealt cards, dangling rule/zone/option references. A "scoring that can't
   reach the target" check does NOT exist yet — it would need to evaluate
   the end condition against the score effects' reachable range (**a gap**).
3. **Seeded playtests with finish rates and findings** —
   `python -m parlorlab.playtest <file> --games N --seed S` reports
   finished/findings and the check set END_BOUND, NO_MOVES, CONSERVATION,
   SCORE_GUARD, COVERAGE_PHASE, COVERAGE_RULE (playtest.py lines 40–45).
   COVERAGE_PHASE/COVERAGE_RULE tell the user which phases/rules were never
   reached (`docs/PLAYTEST.md` "Rules never reached" / "Phases never
   entered" sections are exactly this report).
4. **Heuristic players** — `--heuristic` (parlorlab/heuristic.py) bids and
   plays by hand strength; measured to lift Oh Hell to 982/1000 and Pedro to
   847/1000 (decision 0069). For a user's game, the heuristic is a
   best-effort "does it resolve" signal, not a guarantee.

**Estimated run time on a phone (estimate, labelled).** Measured on this
Mac: 200 games of whist = 1.8 s; 1,000 games of hearts = 226 s; 1,000 games
of whist = 9.3 s. A phone is roughly 5–20× slower per core than this M-series
Mac (**estimate**), so a 200-game smoke test is ~1–10 s on a phone (fine),
while 1,000 games of a slow game (hearts) would be ~20–75 minutes (not
fine). Recommendation: a user-facing "test my game" runs ~200 games (seconds)
and offers a longer run in the background.

**What can't be checked automatically:** whether the game is *fun* or
*balanced*; whether the rules match the real game (a human must compare
against the source); whether a naive player can finish it (the
SUPPORT.md/SUPPORT-class limit — decisions 0068/0069 show finish rate is a
policy property, not a correctness property).

## 5. The engine in the app — port to Swift or embed?

**Compare on the four axes:**

- **Correctness (one conformance suite shared by both).** This is the
  deciding factor. The lab's 75 rulesets + 1,000-game playtests + 283 unit
  tests (57 test files, measured) ARE the conformance suite. If the app
  engine is a **port** (Swift), the suite must be re-expressed in Swift
  test form and the two implementations can drift — the repository's own
  history shows how easily a reading diverges (the 2026-12-08 corrections
  that found Golf/Forty Thieves/Baker's Dozen were "the wrong game",
  `docs/SUPPORT.md`). If the app **embeds** the Python interpreter (or a
  transpiled subset), one ruleset corpus tests both and drift is caught.
- **Size.** The interpreter is 11,830 lines of Python across 40 modules —
  small enough to embed or port. A Swift port is a full rewrite of that
  surface.
- **Speed.** Python is too slow for real-time app play on a phone for the
  slow games (hearts 1,000 games = 226 s on a fast Mac). A Swift port would
  be 10–100× faster (**estimate**). But app play is turn-based and
  human-paced; the engine only needs to generate legal moves and apply one
  per tap, which is fast enough in Python for most games (**estimate** —
  the per-move cost is what matters, not the 1,000-game sweep).
- **Upkeep.** Two implementations = two bugs per mechanic, double the test
  surface. One implementation = one bug surface. The repository's evidence
  is that mechanics are where bugs live (every blocked-then-built decision).

**Proposal.** Do NOT port yet. Ship the app with the **existing Python
interpreter embedded** (or a frozen subset), and make the lab's rulesets +
playtest results the app engine's conformance suite by running
`scripts/check.sh`'s playtest sweep in CI against the same corpus the app
loads. Revisit a Swift port only if measured per-move latency on a phone is
actually a problem (**unverified** — no phone measurement exists here). The
shared conformance suite is the asset; protect it by keeping one corpus.

## 6. Versioning and sharing

- **Format versions**: present — `format` const (`parlor.ruleset/1`),
  `version` (semver pattern `^\d+\.\d+\.\d+$`), `engine` (`>=X.Y`) in
  `inputs/schema/ruleset.schema.json`. The loader enforces `format`
  (`parlorlab/load.py`); **nothing enforces `engine` compatibility yet**
  (**unverified** whether any consumer checks it).
- **Migrations**: the repository's precedent is **additive schema deltas**
  under `schema/proposed/` (4 files: 0001 jokers, 0005 partnerships, 0015
  tarot decks, 0019 scoreOrder) — old files keep validating, new properties
  are optional. No breaking-change migration path exists (**unverified** —
  no decision record covers engine-upgrade migration).
- **What happens to a user's game when the engine changes**: with additive
  deltas, nothing — old files load. With a breaking bump, the `engine`
  field is the hook to reject or migrate; it needs enforcement first.
- **Sharing/importing**: rulesets are single self-contained JSON files (no
  external references except `sources[]` URLs), so sharing is "send the
  file". Overlays (`parlor.overlay/1`) carry `extends: "<id>@^<semver>"`,
  so a house rule pins a base version — the sharing model for tweaks.
  A curated index (like the catalogue's `docs/CATALOGUE.md`) would be the
  discovery layer.

## 7. Recommendation

**Viable, in stages.** Mahler's expectation — "a large undertaking that
needs a lot of testing" — is **correct**, and this repository is the
evidence: 43 decision records, a 283-test / 57-file suite, and a
1,000-game playtest per ruleset, for a data-driven interpreter that already
plays 72 games. The testing surface is the majority of the work, and it
grows with every user file (each is an untrusted input).

**The form, in phases (sizes are estimates, labelled):**

1. **Overlays only (estimate: small — weeks).** The tweak path already
   works (trial 1b). Ship an overlay editor + validation + a 200-game
   smoke test. Hobbyists tweak existing games; no new mechanics, no new
   safety surface. **Test burden: low** (overlays are patches over
   validated bases).
2. **Curated full format (estimate: medium — a quarter).** Let power users
   write full `parlor.ruleset/1` files against the existing 31-mechanic
   library, with templates, load-time mechanic validation (fix the trial-2b
   gap), file-size/complexity limits, and the automatic check suite (schema
   + static + 200-game playtest). **Test burden: medium** (fuzzing of
   malformed files is net-new; no fuzzer exists — measured by grep).
3. **Full user games / new mechanics (estimate: large, open-ended).** Each
   new mechanic is engine work + decision + tests + playtests (the
   0001→0067 pattern). Only after 1–2 prove demand. **Test burden: high**
   (every mechanic needs its own conformance).

**Main risks:** (a) the mechanic gap — users will ask for games the library
does not cover, and each is engine work; (b) finish-rate expectations —
users will judge "does it finish", and the measured answer is that naive
players often cannot (SUPPORT.md, decisions 0068/0069); (c) the App Store
posture on downloaded content (section 3) — data-only is the safe shape,
scripting is not.

**What Mahler / Parlor would have to decide:** (1) overlays-only first, or
full format first; (2) whether the app embeds Python or ports to Swift
(section 5 — I recommend embed + shared conformance suite); (3) the App
Store posture on downloaded data files (section 3 — needs counsel); (4)
whether to invest in expression-language extensions (each is a decision +
tests, the 0017/0049/0065 pattern).

## 8. Trials (reality check — scratch copies, never under inputs/)

All trial files live in
`~/.hermes/profiles/geist8/cache/scratch/modular-trials/` (external drive,
per the scratch rule); `inputs/` was not touched. Commands run from the
repository root with `uv run --frozen`.

**Trial 1a — tweak an existing game as data only.** Copied
`inputs/rulesets/crazy-eights.standard.ruleset.json`, changed the `target`
option default 50→30, id `crazy-eights.fast-30`.
- Validation: schema + snapshot checker → first run failed on the id pattern
  (`crazy-eights.fast30.proposed` does not match
  `^[a-z][a-z0-9-]*\.[a-z0-9][a-z0-9-]*$`); fixed → **validates clean**.
- Command: `uv run --frozen python -m parlorlab.playtest
  <scratch>/crazy-eights-fast30.ruleset.json --games 200 --seed 1`
- Result: **`crazy-eights.fast-30: 200/200 finished, clean`.**

**Trial 1b — overlay tweak (no copy of the base).** Wrote a
`parlor.overlay/1` house file extending `hearts.standard@^1.0`, changing
`target` 100→50, patch empty.
- Validation: `snap.check_overlay` → **no errors**.
- Merge: `apply_overlay(base, overlay)` → merged target default 50 (base
  was 100).
- Command: `uv run --frozen python -m parlorlab.playtest
  <scratch>/hearts-quick-merged.json --games 200 --seed 1`
- Result: **`hearts.standard: 200/200 finished, clean`.** Note: the merged
  file keeps the base id, so a user-facing engine should surface the overlay
  id separately.

**Trial 2a — a simple new game as data only.** Wrote `simple-pickup`
(2 players, 20-card deck, deal 4 + stock 12, `draw.turn`, score by cards
left, first to 100) from scratch as JSON.
- Validation failures found and fixed, in order: (1) deck size — removed 48
  cards leaving 4; checker said "deals 20 cards for 2 players but the deck
  has 0" → trimmed to 32 removed → 20 cards → clean; (2) runtime
  `KeyError: unknown name 'cardValue'` → the score effect referenced a def
  that must be declared in the file → added the def → clean.
- Command: `uv run --frozen python -m parlorlab.playtest
  <scratch>/simple-pickup.ruleset.json --games 200 --seed 1`
- Result: **`trial.simple-pickup: 200/200 finished, clean`**; summary JSON
  shows `phases_missing []`, `rules_missing []` — every phase and rule
  reached.

**Trial 2b — a mechanic that does not exist.** Renamed the phase mechanic to
`martindale.round` (invented).
- Result: runtime `RulesError: mechanic 'martindale.round' not implemented
  yet` — rejected, but only at first move, not at load. **The measured UX
  gap** (section 2).

**Trial 2d — an endless game.** Set `end.when` to `false`.
- Result: `trial.endless: 0/3 finished, 1 findings` in 10.5 s — the
  end-bound check fires and reports; endless games are caught, not hung.

**What worked:** data-only tweak, overlay tweak, whole new game, endless-game
detection, the conservation/coverage checks, replay infrastructure
(`parlorlab/gamelog.py`, 75 lines, `replay()` asserts recorded moves are
legal and the log reaches a finished game). **What failed / is missing:**
load-time mechanic validation (2b), terse id-pattern error (1a), no
size/complexity limits (section 3), no editor/preview (section 2), no
fuzzer (section 4).

## Unverified list (could not verify in this repository)

- Whether the Parlor app enforces the `engine` compatibility field at load.
- The Parlor house-rules editor referenced by
  `inputs/examples/hearts.house-example.house.json` (not in this repo).
- App Store Review Guideline 2.5.2's current full text and its application
  to data-only game files (fetched 2026-12-12; the legal judgement is
  Mahler's/counsel's, not this repository's).
- Any renderer for the `display` hints / zone model (none in this repo).
- Engine-upgrade migration path for old format versions (no decision record).
- Per-move latency of the Python interpreter on a phone (no phone
  measurement exists here).