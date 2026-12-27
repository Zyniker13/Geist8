# Status

- **Current milestone:** M3 (Streaming decoder and limits) — the incremental decoder is landing in small green commits. Landed: the resumable bit reader (`StreamBitReader`, `a816eeb`), the `BrotliBitReader` protocol every format decoder reads through (`079742f`), mark/rewind for restarting a paused parse section (`0cf0820`), and the resumable meta-block body loop (`76f0fc6`). Next: the incremental driver (a resumable state machine over `StreamBitReader` that consumes each chunk as it arrives and emits output as written), then `BrotliStreamDecoder` built on it, then MemoryCheck to a counting sink and the bound check in check.sh. The one-shot decoder stays as it is.
- **Last done:** M3 step 2b (`76f0fc6`): the meta-block body loop's mutable state (block-type ring buffers, block lengths, command tree, distance context slice offset, context bytes, remaining length, distance decoder) lives in the struct, so a need-more pause mid-meta-block resumes exactly where it stopped; a completed body is idempotent. The one-shot path is unchanged. 75 tests green; CI green on `76f0fc6`.
- **Next step:** M3 step 2c: the incremental driver — the meta-block loop (header → dispatch → body) as a resumable state machine over `StreamBitReader` that consumes each chunk as it arrives and hands output to a sink as written (window + one meta-block of working state), with unit tests per piece; then `BrotliStreamDecoder` rebuilt on it (replacing buffer-all-then-decode), then MemoryCheck to a counting sink and the bound check in check.sh.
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
- 2026-12-27: M2 step 4 — the meta-block body (ring buffer, block switches, commands); pushed b5251d4; CI green.
- 2026-12-27: one-shot decoder in progress — fixed the Huffman sub-table fill crash, the dictionary unclamped copy length, and the meta-block alignment; 426/816 fixtures decode; check.sh green (52 tests).
- 2026-12-27: fixed the Huffman sub-table fill (create a sub table per key wrap, inside the symbol loop) and the sub-table decode (add value + extra to the root index; drop subBits, not subBits - rootBits); 425/816 fixtures decode; check.sh green (52 tests); pushed 9fdb503; CI green.
- 2026-12-27: fixed the Huffman sub-table decode to peek the index bits instead of reading them (the reference drops the sub-table entry's bits, which are the same bits used for the index); 455/816 fixtures decode; check.sh green (52 tests); pushed 6a1e06a; CI green.
- 2026-12-27: added BitReader.peekBitsPadded and used it in the Huffman decode root peek (the reference reads a fixed 16-bit window unmasked, so a decode near the end of the stream sees zero padding rather than an error); 689/816 fixtures decode; check.sh green (52 tests); pushed c947e22; CI green.
- 2026-12-27: fixed the 4-symbol simple Huffman table to honor the tree-select bit (4-entry all-length-2 table for tree-select 0, 8-entry 1/2/3/3 table for tree-select 1); 728/816 fixtures decode; check.sh green (52 tests); pushed 7f8a7af; CI green.
- 2026-12-27: persisted the ring buffer across meta-blocks (the reference's s->pos and ringbuffer are decoder state reset only at init); fixes the dictionary-vs-LZ77 decision for multi-meta-block streams; 732/816 fixtures decode; check.sh green (52 tests); pushed 704bfae; CI green.
- 2026-12-27: persisted the distance ring buffer and the max_distance high-water mark across meta-blocks (the reference's dist_rb and max_distance are decoder state reset only at init); max_distance is set to max_backward_distance on ring-buffer wrap; 756/816 fixtures decode; check.sh green (52 tests); pushed 550f607; CI green.
- 2026-12-27: mirrored the reference's distance ring buffer protocol exactly (short codes 0..3 roll dist_rb_idx back by 1>>code; the dictionary path compensates the roll instead of pushing; the LZ77 path pushes); 772/816 fixtures decode; check.sh green (52 tests); pushed d50b9ea; CI green.
- 2026-12-27: re-read p1/p2 from the ring buffer at the start of every literal loop (the reference reads ringbuffer[pos-1]/[pos-2] per command, decode.c:2109-2110); stale context bytes after a copy desynced every later literal; 806/816 fixtures decode; check.sh green (52 tests); pushed faf8863; CI green.
- 2026-12-27: fixed the 3-symbol simple prefix code to mirror the reference's BrotliBuildSimpleHuffmanTable case 2 (no sort; val[0] gets the 1-bit codes, val[1]/val[2] the 2-bit codes); all 816 fixtures now decode one-shot; check.sh green (52 tests); pushed 0b1b407; CI green.
- 2026-12-27: fixed the block-type tree alphabet to num_block_types + 2 for every tree type (the reference's HUFFMAN_CODE_1); the treeType-2 type tree was wrongly read with alphabet 26, desyncing multi-block-type streams; 816/816 fixtures still decode; corpus probe: 10/22 decode (alice29 now reaches the right length); check.sh green (52 tests); pushed 14d9470; CI green.
- 2026-12-27: copy LZ77 back-references byte by byte, appending each byte as it is written (the bulk copyBack then reading the last byte repeated the final byte for overlapping copies); 17/22 corpus files now decode (was 10); 816/816 fixtures; check.sh green (52 tests); pushed 73132ef; CI green.
- 2026-12-27: fixed the distance block-length decrement (the reference's ReadDistanceInternal decrements block_length[2] after reading the distance code symbol; without it the distance block switch never fires and the distance context map slice goes stale); all 22/22 corpus files and 816/816 fixtures now decode one-shot identically; added DecodeConformanceTests; check.sh green; pushed 3878ed7; CI green.
- 2026-12-27: M3 step 1 — the resumable bit reader (StreamBitReader): push/setFinal, need-more mid-stream, §1.5.1 error at the final end, padded peek zero-fills only at the final end; 6 tests; check.sh green (73 tests); pushed a816eeb.
