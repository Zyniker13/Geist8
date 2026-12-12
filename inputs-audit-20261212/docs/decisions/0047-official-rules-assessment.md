# 0047 — Assess every ruleset against official rules, and how sources are judged

- **Date:** 2026-12-12
- **Status:** accepted for this pass; the usability rule waits on the maintainer

## Context

The rewrite in decision 0046 worked mostly from Pagat pages. The official
documents for Skat and Belote were never opened, three patience games cited
pages that do not exist, and the four example rulesets had never been compared
with their governing bodies' rules. The maintainer asked for every game to be
checked against its official rules where such rules exist and are free to use,
for problems to be fixed, and for games with several rulesets to have each
source named and compared separately.

## Decision

- "Official" means published by a body that governs the game. A card maker's
  rules, Pagat and reference books are authoritative but not official, and the
  notes label them so.
- A source is used when it can be read freely on its publisher's own site with
  no sign-up, payment or terms to accept. The rules of a game are treated as
  free to use and the wording of a rulebook as protected: only facts are
  compared, nothing is copied, and sources are named by link. This is a working
  judgment for the maintainer to confirm or change, not a legal opinion.
- A source that needs a sign-up, or that could not be opened on its publisher's
  site, is set aside and listed. Copies on other hosts are not used.
- Where no body governs a game, the file is compared with the Pagat page and at
  least one independent source.
- A difference is fixed when the file contradicts the official rule or, with no
  official rule, both sources. Where sources disagree, the file's choice is
  kept and recorded. Where a file calls itself standard and differs from the
  official default, the official rule becomes the default.
- A rule that the format cannot express is recorded, not invented.
- Every changed ruleset gets a patch version. Every ruleset gets an
  "Official-rules assessment" section in its note. `docs/OFFICIAL-RULES.md` is
  the index.

## Consequences

- Nine games now cite an official document that was actually read; the index
  lists the official documents that could not be read and why.
- The Chicago overlay and the Belote scoring changed in substance; saved games
  from the earlier versions will not match.
- The example files in this repository now differ from the engine's copies,
  which need the same edits.
- Open choices where sources disagree are listed in the index for the
  maintainer.
- Nothing was run. Playability still waits on the engine, as in decision 0046.
