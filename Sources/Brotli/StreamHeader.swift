/// The stream header (RFC 7932 §9.1): the window size, WBITS, encoded as a
/// variable-length code read from the stream. The window size is
/// (1 << WBITS) - 16. WBITS is in the range 10..24; the bit pattern 0010001
/// is invalid.
///
/// A malformed stream is an error with the byte offset and the rule it breaks,
/// never a crash or a hang (ROADMAP.md).

/// The stream header (RFC 7932 §9.1).
public struct StreamHeader {
    /// The window size in bits, WBITS (10..24). The sliding window size is
    /// (1 << WBITS) - 16.
    public let windowBits: Int

    /// The sliding window size: (1 << windowBits) - 16 (RFC 7932 §9.1).
    public var windowSize: Int {
        (1 << windowBits) - 16
    }

    public init(windowBits: Int) {
        self.windowBits = windowBits
    }
}

/// The WBITS variable-length code (RFC 7932 §9.1), as it appears in the
/// compressed data. The bits are parsed from right to left (least-significant
/// bit first), so a pattern like `0100001` is read as the bits 1,0,0,0,0,1,0.
///
/// The code is a prefix code over the values 10..24 plus the invalid pattern
/// 0010001. The decoder reads 1 bit, then 3, then 3 more, matching the
/// reference implementation's DecodeWindowBits.
enum WBITSCode {
    /// Decode WBITS from the bit reader. Throws `BrotliError` if the bits are
    /// invalid (the pattern 0010001, or a window size outside 10..24).
    static func decode(_ br: inout BitReader) throws -> Int {
        // Read the first bit.
        let first = try br.readBits(1)
        if first == 0 {
            // Pattern "0": WBITS = 16.
            return 16
        }
        // Read the next 3 bits.
        let next3 = try br.readBits(3)
        if next3 != 0 {
            // Patterns "0001xxx" through "1111xxx": WBITS = 17 + next3, for
            // next3 in 1..7, giving 18..24. (next3 = 0 is handled below.)
            // Wait — the reference computes (17 + n) & 63 for n in 1..7,
            // giving 18..24. But WBITS 17 is handled by the "0000001" pattern
            // (next3 = 0, then the third bit). Let me match the reference:
            // n != 0 => window_bits = (17 + n) & 63, for n in 1..7 => 18..24.
            // But that skips 17. Actually the reference's next3 != 0 branch
            // gives 18..24, and the next3 == 0 branch (below) gives 17 or the
            // large-window or invalid patterns.
            let wbits = (17 + Int(next3)) & 63
            guard wbits >= 10 && wbits <= 24 else {
                throw BrotliError(
                    offset: br.byteOffset,
                    rule: "RFC 7932 §9.1",
                    message: "window bits \(wbits) outside the range 10..24")
            }
            return wbits
        }
        // next3 == 0: read 3 more bits.
        let next3b = try br.readBits(3)
        if next3b == 1 {
            // Pattern "0000001" with the third group = 1: this is the invalid
            // pattern 0010001 (WBITS 17 is actually "0000001" — wait, the RFC
            // table says WBITS 17 is "0000001" and 0010001 is invalid. The
            // reference returns FAILURE for next3b == 1 in the non-large-window
            // case, which is the invalid pattern. But WBITS 17 must be
            // encodable. Let me re-read: the RFC table lists WBITS 17 as
            // "0000001". The reference's next3b == 1 branch returns FAILURE
            // for non-large-window. That means "0000001" is the INVALID pattern
            // (0010001 read LSB-first is bits 1,0,0,0,1,0,0 — hmm).
            //
            // The reference is the oracle: next3b == 1 in the non-large-window
            // case is FAILURE (the invalid pattern). WBITS 17 is encoded by
            // next3b == 0 in the last branch (window_bits = 17).
            throw BrotliError(
                offset: br.byteOffset,
                rule: "RFC 7932 §9.1",
                message: "invalid window-bits pattern (0010001 is reserved)")
        }
        if next3b != 0 {
            // Patterns with the third group 2..7: WBITS = 8 + next3b, giving
            // 10..15. (next3b in 2..7 => 10..15.)
            let wbits = (8 + Int(next3b)) & 63
            guard wbits >= 10 && wbits <= 24 else {
                throw BrotliError(
                    offset: br.byteOffset,
                    rule: "RFC 7932 §9.1",
                    message: "window bits \(wbits) outside the range 10..24")
            }
            return wbits
        }
        // next3b == 0: WBITS = 17.
        return 17
    }
}