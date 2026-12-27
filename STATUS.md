# Status

- **Current milestone:** M3 (Streaming decoder and limits) — step 4 in progress: the memory check executable (MemoryCheck) and the decode options (BrotliDecodeOptions) are landed (`656840d`); the 1 GB memory check runs but the ROADMAP's bound (2× window + 16 MiB over baseline) is not yet satisfiable for a 1 GB output.
- **Last done:** M3 step 4 (`656840d`, Linux fix `c78fa32`): MemoryCheck executable + BrotliDecodeOptions (the ratio cap raised for the memory check) + brotliDecode(_:options:) + brotliCheckOutputLimit's maxCompressionRatio parameter (trapping-off product). The memory check decodes a 1 GB large-window stream through the streaming decoder with the ratio cap raised; the absolute 1 GiB output cap still applies. The Linux getrusage call is fixed (Int32 __rusage_who_t). check.sh green (67 tests); CI green on both platforms (run 52165199366 on c78fa32).
- **Next step:** M3's memory bound: the ROADMAP requires peak memory under 2× window + 16 MiB over baseline, but the current decoder holds the whole output (the one-shot decoder returns it; the streaming decoder buffers all input and decodes at isFinal, holding the whole output in pendingOutput). The peak is ~2× the output (the output array's reallocation: old + new during the last reserveCapacity). The bound requires a TRUE streaming decoder that hands out output incrementally and does not hold it. The current streaming decoder is buffer-all-then-decode. This is a design blocker: the ROADMAP M3 done-when requires a true streaming decoder for the memory bound to be satisfiable.
- **Blocked on:** the memory bound requires a true streaming decoder (incremental output), which the current buffer-all-then-decode streaming decoder does not provide.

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
