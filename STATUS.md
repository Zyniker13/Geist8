# Status

- **Current milestone:** M2 (Decoding) — in progress, steps 1–3 done.
- **Last done:** M2 step 1 (2026-12-27): the command lookup table (§5, 704 entries, `27a9eb1`) and the distance ring buffer + decoder (§4). M2 step 2 (`81681ee`): the context lookup table (§7.1, verified byte-for-byte) and the Huffman table builder (§3.2, a faithful port of `BrotliBuildHuffmanTable`/`DecodeSymbol`). M2 step 3 (`6aab0df`): the static dictionary (122,784 bytes, verified) and its 121 transforms (verified). check.sh green (52 tests); CI green on all three commits.
- **Next step:** M2 step 4: the meta-block body — the ring buffer, the block-switch commands (§6), the context map (§7.1), the literal/distance/command Huffman tree groups, and the meta-block body loop (commands, literals, copies, dictionary words).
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
- 2026-12-27: M2 step 1 — the command lookup table (§5) and the distance ring buffer + decoder (§4); check.sh green (42 tests); pushed 27a9eb1.
- 2026-12-27: M2 step 2 — the context lookup table (§7.1) and the Huffman table builder (§3.2); check.sh green (46 tests); pushed 81681ee.
- 2026-12-27: M2 step 3 — the static dictionary (Appendix A) and its transforms; check.sh green (52 tests); pushed 6aab0df.