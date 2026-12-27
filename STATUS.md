# Status

- **Current milestone:** M0 (Skeleton, data, and CI) — COMPLETE (CI green on both platforms).
- **Last done:** M0 (2026-12-27): package `Brotli` (placeholder), `scripts/check.sh` (build-reference + check-fixtures + run-bounded swift test), `scripts/run-bounded.py`, `scripts/build-reference.sh`, `scripts/make-fixtures.sh` + `scripts/check-fixtures.sh`, CI (`.github/workflows/ci.yml`, actions pinned to SHAs, `contents: read`), vendored google/brotli v1.2.1 (commit `db24a98`) + test corpus with `SOURCE.md`, `scripts/make-fixtures.sh` output (816 fixtures + manifest), and the conformance harness (10 cases, all listed as expected failures). `scripts/check.sh` green locally and on CI (ubuntu-latest and macos-latest, commit `1b58ca9`): reference tool builds, 816 fixtures decode and match the manifest, 1 test passes.
- **Next step:** M1 (bits, prefix codes, and the stream header): the bit reader, the stream header, meta-block headers (including empty, uncompressed, and metadata meta-blocks), and both prefix code forms, with the checks the RFC makes on each. Done when section-named unit tests cover each rule and every corpus and fixture file's meta-block headers parse.
- **Blocked on:** nothing.

## Starting pass counts (M0)

- Conformance cases: 10, all expected to fail (the library is a placeholder).
- Harness test: 1 passing (the harness itself: the case list and expected-failures.txt agree).
- Fixtures: 816 committed (17 inputs x 12 qualities x 4 windows), all decode to their input with the reference tool and match the manifest.
- Reference corpus: 45 `*.compressed*` files in `vendor/brotli/tests/testdata/`, all decode to their original with the reference tool (the `bb.binast` 12 MB WASM binary, which has no `.compressed` pair, is excluded — see `vendor/brotli/SOURCE.md`).

## Needs the Maintainer

- Nothing yet.

## Log

- 2026-12-27: repository set up with README, AGENTS, ROADMAP, and STATUS.
- 2026-12-27: M0 — package, scripts, CI, vendored brotli v1.2.1 + corpus, fixtures, conformance harness; check.sh green; CI green on both platforms (1b58ca9).