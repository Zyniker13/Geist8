// MemoryCheck — the M3 memory check (ROADMAP.md): a release-mode executable
// that decodes a generated 1 GB stream and reports its peak memory from
// getrusage (bytes on macOS, KiB on Linux), so scripts/check-memory.sh can
// compare it against 2× the window plus 16 MiB over the baseline.
//
// Usage: MemoryCheck <stream.br> <window-bits>
//
// The stream is decoded one-shot (the streaming decoder buffers all input
// until the final chunk, so it is the same decode). The output is consumed
// byte for byte (counted, never kept) so the check measures the decoder's
// own allocations, not a retained copy of the output. The exit code is 0 on
// success and 1 on any error; the peak memory is printed as the last line:
//
//     peak-kib <n>
//
// so the shell script can read it without parsing prose.
//
// The 1 GB stream the ROADMAP asks for is a large-window stream (window 30):
// its output:input ratio is ~1.2M:1, far above the library's 100,000:1
// compression-ratio cap (docs/decisions/0001-decoder-limits.md), so the
// one-shot decode would be stopped by the bomb guard before it could measure
// anything. The check therefore decodes through the streaming decoder with a
// generous ratio ceiling raised for the duration of the decode
// (`BrotliDecodeOptions.maxCompressionRatio`); the absolute 1 GiB output cap
// still applies, which is exactly the bound the memory check measures.

import Foundation
import Brotli

/// The peak resident set size of this process in KiB, from getrusage:
/// `ru_maxrss` is bytes on macOS and KiB on Linux (the ROADMAP's units).
func peakResidentKiB() -> Int {
    var usage = rusage()
#if os(Linux)
    // Linux's getrusage takes an Int32 `__rusage_who_t`; RUSAGE_SELF is the
    // same value (0), so the conversion is exact.
    guard getrusage(__rusage_who_t(RUSAGE_SELF.rawValue), &usage) == 0 else {
        return -1
    }
#else
    guard getrusage(RUSAGE_SELF, &usage) == 0 else {
        return -1
    }
#endif
#if os(macOS)
    return Int(usage.ru_maxrss / 1024)
#else
    return Int(usage.ru_maxrss)
#endif
}

func fail(_ message: String) -> Never {
    FileHandle.standardError.write((message + "\n").data(using: .utf8)!)
    exit(1)
}

guard CommandLine.arguments.count == 3,
      let windowBits = Int(CommandLine.arguments[2]),
      windowBits >= 10, windowBits <= 30 else {
    fail("usage: MemoryCheck <stream.br> <window-bits>")
}

let streamPath = CommandLine.arguments[1]
let data: Data
do {
    data = try Data(contentsOf: URL(fileURLWithPath: streamPath))
} catch {
    fail("cannot read \(streamPath): \(error)")
}

// The baseline: the process's peak resident set before the decode. The
// decoder's own overhead is the peak over this baseline.
let baselineKiB = peakResidentKiB()
guard baselineKiB >= 0 else {
    fail("getrusage failed")
}

// Decode through the streaming decoder with the ratio ceiling raised for the
// 1 GB memory check (the absolute 1 GiB cap still applies). The output is
// counted, never retained: the check measures the decoder's allocations, not
// a copy of the decoded stream.
var outputBytes = 0
do {
    var decoder = BrotliStreamDecoder(options: BrotliDecodeOptions(
        maxCompressionRatio: Int.max))
    let input = [UInt8](data)
    let chunk = 1 << 20
    var i = 0
    while i < input.count {
        let end = min(i + chunk, input.count)
        try decoder.update(Array(input[i ..< end]), isFinal: end == input.count)
        outputBytes += decoder.drainOutput().count
        i = end
    }
} catch {
    fail("decode failed: \(error)")
}

let peakKiB = peakResidentKiB()
guard peakKiB >= 0 else {
    fail("getrusage failed")
}

print("decoded-bytes \(outputBytes)")
print("baseline-kib \(baselineKiB)")
print("peak-kib \(peakKiB)")