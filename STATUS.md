# Status

- **Current milestone:** M1 (Bits, prefix codes, and the stream header) — COMPLETE.
- **Last done:** M1 (2026-12-27): the bit reader (§1.5.1, `fd84693`), the stream header (§9.1, `0848960`), the meta-block header (§9.2, `35ac105`), and the prefix codes (§3, `e737055`); plus the M1 "Done when" conformance test: every corpus (45) and fixture (816) file's meta-block header parses. check.sh green (36 tests). CI green on both platforms for `e737055`.
- **Next step:** M2 (Decoding): commands, insert and copy lengths, the distance codes and ring buffer, block switches, context modeling, the static dictionary, and the transforms. Done when every corpus and fixture file decodes one-shot to its original, every entry in `bad-streams.json` gives its error, and `expected-failures.txt` is empty.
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
- 2026-12-27: M1 — bit reader (§1.5.1), stream header (§9.1), meta-block header (§9.2), prefix codes (§3); every corpus (45) and fixture (816) meta-block header parses; check.sh green (36 tests); CI green on both platforms (e737055).