# 0001 — Decoder limits (decompression-bomb protection)

## Context

ROADMAP.md M3 requires "the limits" and "Safe by default: ... limits on output
size and on the ratio of output to input stop decompression bombs, each with a
test." The conformance harness has a `limits` case (milestone M3) that is still
expected to fail.

The Brotli format itself imposes only loose bounds on a single stream:

- A meta-block declares up to `0xFFFFFF` (16,777,215) uncompressed bytes
  (MNIBBLES = 6 nibbles).
- A single insert-and-copy command can insert up to 16,799,809 literal bytes
  (the largest command-code offset plus its extra bits) and copy up to
  16,779,333 bytes.
- A large-window stream (WBITS escape, window 10..30) has a ring buffer up to
  2^30 = 1 GiB.

So a handful of compressed bytes can declare a huge output: a decompression
bomb. The reference C decoder does not cap output either — it writes into a
caller-provided buffer and relies on the caller to size it. A Swift library
that returns `[UInt8]` has no such caller buffer, so an unbounded decode is an
unbounded allocation: the library must impose its own limits or it is not
"safe by default".

### Measured ratio distribution (the oracle data)

Measured across the vendored corpus and the 816 fixtures (838 input/compressed
pairs):

- 207/838 pairs exceed a 1000:1 output:input ratio.
- The maximum is 80,660:1 (`window1m.bin`, 1 MiB of zeros compressed to ~13
  bytes — maximally compressible degenerate data).
- Excluding degenerate all-zero / repetitive inputs, the maximum is 3,463:1
  (`backward65536.compressed`).
- No pair exceeds 100,000:1.

So a ratio cap at 1000:1 would reject 207 legitimate fixtures. A ratio cap is
too blunt to be the primary guard: degenerate-but-valid data (all-zero, highly
repetitive) compresses to enormous ratios. The ratio cap can only be a
backstop, set above every legitimate ratio.

## Decision

Add two library-level limits, enforced as the output grows, throwing a
`BrotliError` with a distinct rule when exceeded:

1. **Absolute output cap** — `brotliMaxOutputBytes = 1 GiB` (2^30). No single
   stream may decode to more than this. It is the ceiling on the largest window
   the format allows (a large-window stream's ring buffer is at most 2^30), so
   a legitimate stream is never cut off by it, but it stops an unbounded
   allocation. This is the primary bomb guard: it bounds memory regardless of
   the input.

2. **Compression-ratio cap** — `brotliMaxCompressionRatio = 100_000`. The
   decoded output may not exceed 100,000× the compressed input size. Every
   legitimate pair in the corpus and fixtures is under this (the max is
   80,660:1), so the cap never fires on legitimate data; a bomb (a few bytes
   expanding to gigabytes at a ratio above 100,000:1) is caught even if it is
   under the absolute cap. The ratio is checked against the *total* input
   length, so it is the same for one-shot and streaming.

Both limits are enforced at the same point: whenever the decoder appends bytes
to the output (literals, LZ77 copies, dictionary words, uncompressed
meta-blocks), it checks the running total against both caps and throws before
the allocation can grow past them. The checks live in the meta-block body and
the one-shot loop, so they cover every output path.

The limits are module-level `public let` constants so a test can reference them
and a future caller can see them; they are not configurable per-decode in this
milestone (a configurable limit is a later concern; the ROADMAP asks for limits
that "stop a bomb", not tunable ones).

## Consequences

- A decompression bomb (a tiny input declaring a huge output) throws
  `BrotliError` with a distinct rule instead of allocating unbounded memory.
- Legitimate streams (the vendored corpus, the 816 fixtures, the 1 GB memory
  check's generated stream) are under both caps and are unaffected.
- The ratio cap (100,000:1) is above every legitimate ratio in the oracle data
  (max 80,660:1), so it never rejects valid data; the absolute cap (1 GiB) is
  the ceiling a bomb hits first in practice.
- The streaming decoder delegates to the one-shot decoder, so it inherits both
  limits unchanged.
- A future milestone may make the limits configurable per-decode; until then
  they are fixed constants.