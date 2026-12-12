# Modular game engine — feasibility assessment (research, 2026-12-12)

Research only, no engine build. Question from Mahler: is it viable to build
a card-game engine for Parlor that loads each game from a modular game file,
so users can add their own games or tweak existing ones — and is Mahler's
expectation that it is "a significant undertaking that needs a lot of
testing" correct?

## Verdict

**Viable with limits.** The engine this repository already is — a
data-driven interpreter over `parlor.ruleset/1` JSON files — is most of the
way to a modular game engine: 72 of 75 rulesets in the repository (31
catalogue + 41 proposed) load from a data file and play with zero interpreter
changes for the file's own content (docs/PLAYTEST.md, docs/SUMMARY.md
Coverage block). The limits are real and measured: games whose rules need a
mechanic the interpreter has never seen still need new interpreter code
(26 distinct mechanics exist, parlorlab/ has 40 modules, 11,830 lines), and
the "does it finish" question is bounded by player policy, not by the file
format (docs/SUPPORT.md; decision 0068/0069). Mahler's expectation is
**correct**: the repository's own history is the evidence — every blocked
game that shipped needed engine work first (decisions 0015, 0054, 0064,
0065, 0067), and the testing surface (283 tests, 57 test files, plus
1,000-game playtests per ruleset) is already large for 75 rulesets. A
user-facing modular engine multiplies that surface by the number of unknown
files users bring.

## 1. Verdict and main reasons

- **Viable**: the format already is the modular game file. A game is
  `parlor.ruleset/1` JSON — deck, zones, vars, defs (small expressions),
  phases (mechanic + params), effects, end condition. Two trials in this
  research (section 10) confirm a whole new game and a tweaked existing game
  load, validate, and playtest clean as data alone.
- **Limits**: (a) a new *mechanic* needs interpreter code — measured: the
  catalogue's 34 rulesets use 26 distinct mechanics, and every M16–M21
  milestone that unblocked a game added a mechanic or top-level primitive
  (decisions 0064 midTrick, 0065 scoreOrder, 0066 whist round via existing
  primitives, 0067 session wrapper + stops.play); (b) finish rates under
  naive players are a policy problem, not a format problem (docs/SUPPORT.md:
  spades, klondike/freecell/spider; decisions 0068, 0069); (c) the DSL's
  expression language is deliberately small — user files that need richer
  computation hit its ceiling (docs/DSL-SURVEY.md lines 25–27).
- **Mahler's "significant undertaking, a lot of testing"**: correct. The
  evidence is the repository's own history — 43 decision records, of which a
  large share are "blocked → scoped → built with engine changes", and a test
  suite that grew to 283 tests / 57 files alongside 75 rulesets.

## 2. How far the format and interpreter already go

- **Data alone**: 72 rulesets ship as data (docs/SUMMARY.md Coverage: 35
  proposed ship clean + 6 documented exceptions + 31 catalogue play end to
  end, docs/PLAYTEST.md). A ruleset needs no code for its deck, deal shape,
  zones, variables, expressions, phases (within the 26 mechanics), effects,
  and end condition.
- **How often a new game needed new interpreter code**: every time the game
  needed a mechanic that did not exist. Measured from the milestones:
  M16 added 8 mechanics across 12 games (one mechanic per game, SUMMARY.md
  "M16 — one mechanic per milestone"); M18 added `midTrick` (decision 0064);
  M19 added `scoreOrder` (decision 0065); M21 added the session wrapper +
  `stops.play` (decision 0067). Counter-examples where data alone sufficed:
  decision 0017 (fractional scoring — integer thirds in the DSL, no engine
  change), decision 0066 (Preferans' whist round — composed from existing
  `rotateTo`/`skipWhen` primitives, no new primitive), decision 0007/0011
  (no schema delta). So the honest ratio is: **composition of existing
  mechanics and options is free; a new decision shape needs code.**
- **The interpreter is already modular**: one module per mechanic family
  (parlorlab/: 40 modules), a shared expression evaluator (expr.py, 639
  lines), a pure-function engine (engine.py, 817 lines; `legal_moves`/`apply`
  return new states — decision 0002-m1-architecture), and a loader with
  structural validation (load.py, 311 lines).

## 3. Options compared

- **Declarative files only (the current design, extended).** Can express:
  deck composition, deal shapes, turn orders, trick legality/winner rules,
  auctions/ladders, melding, shedding, patience stacks, scoring effects,
  end conditions, and options for parameter variants. Cannot express: a
  decision shape no mechanic covers (e.g. a custom betting round with
  side-pots), computation beyond the small DSL (ternaries, aggregates,
  `where()` selectors), or state the zones/vars model does not have.
  Evidence: the 26 mechanics cover 75 rulesets; the blocked-then-built list
  is exactly the list of shapes the mechanics did not cover.
- **Declarative files + a small sandboxed expression/scripting language.**
  The DSL already is this, at small scale (defs are single expressions;
  effects are a fixed set of effect kinds). Extending it (loops, richer
  aggregates, user functions with bodies) would move the "new mechanic"
  line for *scoring and legality* games — the class where most catalogue
  games live — without opening arbitrary code. Cost: the expression
  evaluator (expr.py) and its validation grow; every new construct needs
  the same test treatment as a mechanic (the repository's history shows
  each addition costs a decision + tests + playtests).
- **Full scripting (e.g. Lua/JS embedded).** Expresses anything, at the
  cost of: sandboxing (a user file must not read the filesystem, spawn
  processes, or run forever — see section 6), determinism (replays and
  seeded playtests require the script to be a pure function of state +
  seed), and reviewability (a 500-line script is not auditable the way a
  JSON ruleset is). The repository's own architecture decision (0002-m1:
  "interpreting mechanics with a generic effect VM only — rejected:
  per-mechanic params need bespoke logic anyway") argues against a
  script-everything design: the bespoke logic does not disappear, it just
  moves into user files where the engine cannot validate it.

## 4. What a game file needs

- **Format and schema versions**: already present — `format` const
  (`parlor.ruleset/1`), `version` (semver pattern), `engine` (`>=X.Y`) in
  inputs/schema/ruleset.schema.json. A modular engine needs these to be
  *enforced* at load (they are: load.py checks format; the schema is
  Draft 2020-12) and a compatibility story when the engine changes (the
  `engine` field is the hook; nothing enforces it yet — **unverified**
  whether any consumer checks it).
- **Validation**: two layers exist — JSON Schema (structural) and the
  snapshot consistency checker (inputs/scripts/consistency.py, 352 lines:
  unique ids, deck size vs dealt cards, phase-graph reachability, rule
  references, zone/option references). scripts/check_proposed.py wires both
  for proposed files. A user-facing engine needs these as *edit-time*
  feedback, not just CI.
- **Compatibility when the engine changes**: the repository's precedent is
  additive schema deltas under schema/proposed/ (4 files: 0001 jokers, 0005
  partnerships, 0015 tarot decks, 0019 scoreOrder) — old files keep
  validating. A breaking change would need a format version bump and a
  migration path; none exists yet (**unverified** — no decision record
  covers engine-upgrade migration).
- **Overlays for tweaking without copying**: already designed and
  implemented — `parlor.overlay/1` (load.py `load_overlay`/`apply_overlay`,
  95–175; DSL-SURVEY.md lines 8–12: options overrides + JSON-Patch-like
  `add/replace/append/remove` with named-index paths like
  `/phases/byId/score/params/effects`). Verified in this research (section
  10, trial 1b): a hearts overlay changing `target` 100→50 validated and
  the merged ruleset playtested 200/200 clean. The catalogue's own decision
  (inputs/docs/decisions/0002-key-variants-options-vs-files) already splits
  variants into options (parameter) vs overlays (structural).

## 5. What users need to write one

- **Clear error messages**: the loader raises `LoadError` with file + key
  (load.py), the schema reports JSON-path errors, and check_proposed prints
  them per file. Measured gap: the engine's mechanic errors are Python
  exceptions at play time (`RulesError: mechanic 'martindale.round' not
  implemented yet` — trial 2c below), not load-time validation; a user
  writing an unknown mechanic learns at first move, not at save. **This is
  the biggest measured UX gap.**
- **Editor or form**: none exists. The file is hand-written JSON; the
  catalogue's own house-rule editor is referenced in
  inputs/examples/hearts.house-example.house.json (`provenance.createdWith:
  "Parlor 1.0 (house-rules editor)"`) but is not in this repository
  (**unverified** — it lives in the Parlor app, not here).
- **Preview**: none. A user cannot see the deal or a sample hand without
  running the engine.
- **Automatic playtesting**: exists and is the strongest asset —
  `python -m parlorlab.playtest <file> --games N --seed S` runs seeded
  games and reports finished/findings/phase-coverage/rule-coverage
  (playtest.py: END_BOUND, NO_MOVES, CONSERVATION, SCORE_GUARD,
  COVERAGE_PHASE, COVERAGE_RULE checks). A user-facing engine would wrap
  this as "test my game" with the same checks.

## 6. Safety with files from strangers

- **Endless games**: measured — a ruleset whose `end.when` can never fire
  runs to the move bound and reports `end-bound` (trial 2d: 3 games, 0
  finished, 1 finding, 10.5 s for 3 games at the 20,000-move default bound;
  playtest.py DEFAULT_BOUND = 20_000, EXCEPTION_BOUND = 400). The bound
  works; a user-facing engine needs it enforced (it is, in the playtester)
  plus a per-file move budget and a wall-clock cap.
- **Huge files / resource limits**: no limits exist. The deck-size check
  (consistency.py) bounds dealt cards, but nothing bounds file size, zone
  count, expression nesting, or effect-list length. A malicious file could
  nest expressions or enumerate huge zones. **Unverified** what the Parlor
  app does; in this repository the loader has no size guard.
- **App Store rules on downloaded content**: not addressed anywhere in this
  repository (**unverified** against the current App Store Review
  Guidelines — outside source:
  https://developer.apple.com/app-store/review/guidelines/ — the general
  shape is that apps may not change general purpose behavior by downloaded
  code, but a *data* format interpreted by a fixed engine is the standard
  exempt shape; a scripting option (section 3) would likely not be). This
  is a product decision for Mahler, flagged not resolved.

## 7. Computer opponents and table layout for an unseen game

- **Opponents**: the playtester's random player works for any ruleset
  (every one of the 75 played under it), and the heuristic policies
  (parlorlab/heuristic.py, `--heuristic`) cover bidding/play for contract
  games — measured: Oh Hell 982/1000, Pedro 847/1000 under the heuristic,
  but Contract Bridge 0/200 and Preferans 0/200 (decision 0069). For an
  unseen game the engine can offer random play (safe) and the generic
  heuristics (best-effort); game-specific AI cannot be assumed. A user game
  that needs skilled play to be fun will read as "broken" unless the engine
  degrades gracefully (the SUPPORT.md exception pattern is the precedent).
- **Table layout**: the ruleset carries `display` hints (layout,
  scoreSheet) and the zone model (scope seat/shared, visibility, faceDown,
  ordered) is enough for the renderer to place hands/stock/discard/trick.
  Mechanic-specific zones (foundation, tableau columns, layout rows) are
  named in the file, so a renderer can be generic over zones — **but no
  renderer exists in this repository** (unverified against the Parlor app).

## 8. Test plan (and its size vs the engine)

- **Conformance games**: the catalogue is the conformance suite — 31
  catalogue + 41 proposed rulesets, each with a 1,000-game playtest
  (docs/PLAYTEST.md, docs/SUMMARY.md Coverage). For a modular engine these
  become the regression corpus: every engine change re-runs all 72.
- **Property tests**: already exist as checks in the playtester — card
  conservation (CONSERVATION), no dead turns (NO_MOVES), score sanity
  (SCORE_GUARD), end bound (END_BOUND), phase/rule coverage
  (COVERAGE_PHASE/COVERAGE_RULE). Plus unit properties in tests/ (283
  tests: e.g. test_playtest.py full-deal conservation across families,
  test_discard_toseat conservation).
- **Fuzzing of game files**: does not exist (no fuzz/hypothesis usage
  found — measured by grep). This is the biggest *new* testing work for a
  modular engine: generate malformed/adversarial files, assert the loader
  rejects or bounds them, assert the playtester never hangs. The repository
  has no precedent for it.
- **Replay tests**: exist — parlorlab/gamelog.py (75 lines) records a game
  and `replay()` rebuilds it asserting recorded moves are legal and the log
  reaches a finished game. Determinism (pure `legal_moves`/`apply`, seeded
  rng) is what makes this work; any scripting option must preserve it.
- **Size vs the engine**: the test suite is already 283 tests / 57 files
  for a 11,830-line engine — roughly 1 test-line per engine-line at the
  file level, and each ruleset carries a 1,000-game playtest. A modular
  engine's testing surface is *larger* than the engine's code surface,
  because every user file is an untrusted input. Mahler's expectation holds:
  testing is the majority of the work.

## 9. Effort by phase, smallest useful first version, stop conditions

Estimates are **estimates** (labelled), based on the repository's own
milestone cadence (M13–M24 shipped ~12 milestones over ~4 days of focused
agent work, each milestone = mechanic + rulesets + tests + playtests).

- **Phase 1 — harden what exists (estimate: 1–2 weeks).** Load-time
  validation of mechanic names (turn trial 2c's runtime RulesError into a
  load error), file-size/complexity limits, enforce `engine` compatibility,
  error messages that name the path. Smallest useful first version: **a
  "validate my game file" command** that runs schema + consistency + a
  200-game playtest and prints a report — this is 80% of check_proposed.py
  plus the playtester, both of which exist.
- **Phase 2 — user loop (estimate: 2–4 weeks).** Editor/form or at least
  templates, preview (deal + first trick), automatic playtest button,
  overlay editor for tweaks (the overlay format exists; the editor does
  not).
- **Phase 3 — safety for strangers (estimate: 2–4 weeks).** Resource
  limits, fuzzing corpus, sandboxing if any scripting is added, App Store
  review of the downloaded-content posture.
- **Phase 4 — expression extensions (estimate: open-ended, per construct).**
  Each new DSL construct costs a decision + evaluator work + tests +
  playtests (the 0017/0049/0065 pattern).
- **Biggest risks**: (1) the mechanic gap — users will ask for games the
  26 mechanics do not cover, and each is engine work (the repository's
  history is unambiguous); (2) finish-rate expectations — users will judge
  their game by "does it finish", and the measured answer is that naive
  players often cannot (SUPPORT.md, decisions 0068/0069); (3) testing
  surface — fuzzing + untrusted files is net-new work with no precedent.
- **What would make me stop**: evidence that users want *scripted* games
  (then the declarative bet is wrong and the architecture decision should
  be revisited before building), or that the App Store posture forbids
  downloaded content entirely (then only Phase 1–2 ship, as a desktop/web
  tool).

## 10. Trials (reality check — scratch copies, never under inputs/)

All trial files live in
`~/.hermes/profiles/geist8/cache/scratch/modular-trials/` (external drive,
per the scratch rule); `inputs/` was not touched.

**Trial 1a — tweak an existing game as data only.** Copied
`inputs/rulesets/crazy-eights.standard.ruleset.json`, changed the `target`
option default 50→30 and the id to `crazy-eights.fast-30`.
- Validation: schema + snapshot checker → first run failed on the id pattern
  (`crazy-eights.fast30.proposed` does not match
  `^[a-z][a-z0-9-]*\.[a-z0-9][a-z0-9-]*$`), fixed to `crazy-eights.fast-30`
  → **validates clean**.
- Command: `uv run --frozen python -m parlorlab.playtest
  <scratch>/crazy-eights-fast30.ruleset.json --games 200 --seed 1`
- Result: **`crazy-eights.fast-30: 200/200 finished, clean`.** A data-only
  tweak of an existing game works end to end.

**Trial 1b — overlay tweak (no copy of the base).** Wrote a
`parlor.overlay/1` house file extending `hearts.standard@^1.0` changing
`target` 100→50, patch empty.
- Validation: `snap.check_overlay` → **no errors**.
- Merge: `apply_overlay(base, overlay)` → merged target default 50 (base
  was 100).
- Command: `uv run --frozen python -m parlorlab.playtest
  <scratch>/hearts-quick-merged.json --games 200 --seed 1`
- Result: **`hearts.standard: 200/200 finished, clean`.** Overlays work as
  the tweak mechanism; note the merged file keeps the base id (the playtest
  reports `hearts.standard`), so a user-facing engine should surface the
  overlay id separately.

**Trial 2a — a simple new game as data only.** Wrote `simple-pickup`
(2 players, 20-card deck, deal 4 + stock 12, `draw.turn` mechanic, score by
cards left, first to 100 wins) from scratch as JSON.
- Validation failures found and fixed, in order: (1) deck size — removed 48
  cards leaving 4, checker said "deals 20 cards for 2 players but the deck
  has 0" → trimmed the remove list to 32 → 20 cards → clean; (2) runtime
  `KeyError: unknown name 'cardValue'` → the score effect referenced a
  `cardValue` def that must be declared in the file's `defs` (crazy-eights
  declares it; a new game must too) → added the def → clean.
- Command: `uv run --frozen python -m parlorlab.playtest
  <scratch>/simple-pickup.ruleset.json --games 200 --seed 1`
- Result: **`trial.simple-pickup: 200/200 finished, clean`**, summary JSON
  shows `phases_missing []`, `rules_missing []` — every phase and rule
  reached. A whole new game as data alone works.

**Trial 2b — a mechanic that does not exist.** Renamed the phase mechanic
to `martindale.round` (invented).
- Result: runtime `RulesError: mechanic 'martindale.round' not implemented
  yet` — the engine rejects it, but only at first move, not at load. This is
  the measured UX gap (section 5).

**Trial 2d — an endless game.** Set `end.when` to `false`.
- Result: `trial.endless: 0/3 finished, 1 findings` in 10.5 s — the
  end-bound check fires and reports, so endless games are caught, not hung.

**What worked**: data-only tweak, overlay tweak, whole new game, endless-game
detection, replay infrastructure (gamelog.py), conservation/coverage checks.
**What failed / is missing**: load-time mechanic validation (2b), id-pattern
error message is terse (1a), no size/complexity limits (section 6), no
editor/preview (section 5), no fuzzer (section 8).

## Unverified list (could not verify in this repository)

- Whether the Parlor app enforces the `engine` compatibility field at load.
- The Parlor house-rules editor referenced by
  inputs/examples/hearts.house-example.house.json (not in this repo).
- App Store Review Guidelines' current text on downloaded content (outside
  source, linked in section 6; not fetched here).
- Any renderer for the `display` hints / zone model (none in this repo).
- Engine-upgrade migration path for old format versions (no decision record).