# Roadmap

Goal: `swift-brotli` 0.1.0 is a dependency-free Swift library (5.10+, macOS 13+, iOS 16+, and Linux) that decodes and encodes the Brotli compressed data format exactly as RFC 7932 defines it, streaming in both directions, with identical results on every platform.

Fixed choices:
- Swift Package Manager only, with one library product, `Brotli`, and an MIT license.
- No dependencies outside the Swift standard library and Foundation: no zlib, no `Compression` framework, and no C code in the product.
- The specification is RFC 7932 (Brotli Compressed Data Format). Name it in `docs/SPEC.md`, cite sections by number in comments and test names, and write the rules in your own words. The static dictionary (RFC 7932 Appendix A) and the transforms (Appendix B) come from the reference implementation's `dictionary.bin` and its source, vendored with the license; the dictionary is a string literal or a package resource decoded at first use, never a large typed array literal, and a test checks its size and SHA-256 against the RFC.
- The reference implementation, google/brotli (MIT), at its latest release tag when M0 starts, vendored under `vendor/brotli/` with `SOURCE.md` naming the tag, the commit, and the license. Its C sources are test tooling only: `scripts/build-reference.sh` builds the `brotli` command-line tool with the runner's C compiler (no setup action) into a scratch folder. They are never part of a product.
- Streaming: the decoder takes input in chunks of any size and hands out output as it is ready, with the same result as the one-shot call; the encoder takes input in chunks, supports flush and finish, and never holds more than its window and one meta-block of input. Window sizes 10 to 24 (and the large-window extension only if a decision adds it later).
- Encoder qualities 0 to 11 with the same meaning as the reference (faster and larger at 0, slower and smaller at 11). The output need not match the reference byte for byte; it must decode with the reference tool to the same bytes.
- `scripts/check.sh` runs exactly what CI runs (`ubuntu-latest` and `macos-latest`, free on public repositories). It runs `swift test` through `scripts/run-bounded.py`.
- Safe by default: a malformed stream is an error with the byte offset and the rule it breaks, never a crash or a hang, and limits on output size and on the ratio of output to input stop decompression bombs, each with a test.

Oracles:
- **The reference test corpus.** The vendored `tests/testdata/` files: every `*.compressed*` file must decode to its original byte for byte, one-shot and streaming at chunk sizes 1 to 64 and at a few large sizes.
- **Fixtures made by the reference tool.** `scripts/make-fixtures.sh` uses the built `brotli` tool to compress a committed set of inputs (text in several languages, binary, random, all-zero, repetitive, empty, one byte, and sizes around meta-block and window boundaries) at every quality from 0 to 11 and window sizes 10, 16, 22, and 24, and commits the compressed files with a `manifest.json` (input SHA-256, quality, window, compressed SHA-256). The decoder must read every one.
- **Cross-checks of the encoder.** For every input, quality, and window in the fixture set, plus 1,000 seeded random inputs, the library's output is decoded by the reference tool from `check.sh` and must give back the input. A test also checks that quality 11 output is within 5% of the reference tool's size on the text inputs, and that a higher quality is never larger than quality 0 on any fixture input.
- **The specification.** Each part of the format is a test with its section in the name: the stream header and window bits, meta-block headers (including empty and uncompressed meta-blocks and metadata), prefix codes (simple and complex), the block switch commands, context modeling for literals and distances, the distance codes and the distance ring buffer, the static dictionary references and all 121 transforms, and the end of the stream.
- **Malformed streams.** A hand-written list in `Tests/Fixtures/bad-streams.json`, each built by a committed script with its exact error: a bad window value, a reserved bit set, an invalid prefix code (over-subscribed and incomplete), a block count past the limit, a distance past the start of the output, a dictionary reference past the dictionary, a transform index past the table, a meta-block longer than declared, padding bits that aren't zero, data after the last meta-block, and truncation at every stage.
- **Fuzzing.** 100,000 mutated streams (seeded) never crash or hang, and every round trip of seeded random input through the encoder and decoder gives back the input; record the run in `docs/FUZZ.md`.

Cases expected to fail for now are listed in `Tests/Conformance/expected-failures.txt`, one file and reason per line, and are never skipped silently. The harness fails on any failing case the list doesn't name, and on any listed case that passes, so the list only ever shrinks.

## M0: Skeleton, data, and CI
Package `Brotli`, `scripts/check.sh` (with `scripts/run-bounded.py`), `scripts/build-reference.sh`, `.github/workflows/ci.yml` (actions pinned to SHAs, `contents: read`), the vendored reference sources and corpus with `SOURCE.md`, `scripts/make-fixtures.sh` and its committed output, and a harness that prints the pass count. Every case fails at first, so list them all.
Done when: `scripts/check.sh` passes locally and on CI, and `STATUS.md` records the starting pass counts.

## M1: Bits, prefix codes, and the stream header
The bit reader, the stream header, meta-block headers (including empty, uncompressed, and metadata meta-blocks), and both prefix code forms, with the checks the RFC makes on each.
Done when: section-named unit tests cover each rule, and every corpus and fixture file's meta-block headers parse.

## M2: Decoding
Commands, insert and copy lengths, the distance codes and ring buffer, block switches, context modeling, the static dictionary, and the transforms.
Done when: every corpus and fixture file decodes one-shot to its original, every entry in `bad-streams.json` gives its error, and `expected-failures.txt` is empty.

## M3: Streaming decoder and limits
Input in chunks of any size, output as it is ready, and the limits.
Done when: streaming equals one-shot for every corpus and fixture file at every chunk size from 1 to 64, a release-mode executable run from `check.sh` decodes a generated 1 GB stream with peak memory (from `getrusage`, bytes on macOS and KiB on Linux) under 2 times the window plus 16 MiB over its baseline, and each limit stops a bomb with its error.

## M4: Encoder
Quality 0 and 1 first (fast paths), then the middle qualities (hash chains, block splitting), then 10 and 11 (optimal parsing with the reference's cost model, described in your own words). Static dictionary matches at the higher qualities. Streaming input, flush, and finish.
Done when: the reference tool decodes every encoder cross-check case to its input, the size checks in the Oracles section hold, and the encoder's streaming and one-shot output decode to the same bytes for every fixture input at chunk sizes 1, 7, 64, and 65,536.

## M5: Fuzzing and performance
The fuzz run, and a benchmark in release mode against the built reference tool on the same machine and inputs, for decoding and for qualities 1, 5, 9, and 11.
Done when: the fuzz run is recorded with zero crashes and hangs, `docs/PERF.md` records release-mode numbers, decoding runs at no less than a third of the reference tool's speed, and decode time grows no more than 2.2 times when the input doubles.

## M6: Documentation and 0.1.0
README API guide (one-shot and streaming, decoding and encoding, qualities and windows, limits, and errors) with every example run by a test, and `CHANGELOG.md`.
Done when: the tag is pushed on a commit whose CI is green on both platforms, and `expected-failures.txt` is still empty. Then list "Move to BITS-Freeware" under Needs the Maintainer.
