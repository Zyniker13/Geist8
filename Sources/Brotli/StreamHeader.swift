/// The stream header (RFC 7932 §9.1): the window size, WBITS, encoded as a
/// variable-length code read from the stream. The window size is
/// (1 << WBITS) - 16. WBITS is in the range 10..24; the bit pattern 0010001
/// is invalid.
///
/// A malformed stream is an error with the byte offset and the rule it breaks,
/// never a crash or a hang (ROADMAP.md).

/// The stream header (RFC 7932 §9.1).
public struct StreamHeader {
    /// The window size in bits, WBITS (10..24, or 10..30 for a large-window
    /// stream). The sliding window size is (1 << WBITS) - 16.
    public let windowBits: Int
    /// Whether this is a large-window stream (the WBITS escape pattern
    /// 0010001 followed by a second 6-bit window-bits field, window 10..30).
    public let largeWindow: Bool

    /// The sliding window size: (1 << windowBits) - 16 (RFC 7932 §9.1).
    public var windowSize: Int {
        (1 << windowBits) - 16
    }

    public init(windowBits: Int, largeWindow: Bool = false) {
        self.windowBits = windowBits
        self.largeWindow = largeWindow
    }
}

/// The WBITS variable-length code (RFC 7932 §9.1), as it appears in the
/// compressed data. The bits are parsed from right to left (least-significant
/// bit first), so a pattern like `0100001` is read as the bits 1,0,0,0,0,1,0.
///
/// The code is a prefix code over the values 10..24 plus the escape pattern
/// 0010001, which starts a large-window stream: after the escape, one more bit
/// is read (1 is invalid), and then a second 6-bit window-bits field gives the
/// window (10..30).
///
/// The decoder reads 1 bit, then 3, then 3 more, matching the
/// reference implementation's DecodeWindowBits.
enum WBITSCode {
    /// The decoded window bits and whether the stream is large-window.
    struct Result {
        let windowBits: Int
        let largeWindow: Bool
    }

    /// Decode WBITS from the bit reader. Throws `BrotliError` if the bits are
    /// invalid (the escape pattern's continuation bit set, or a window size
    /// outside the allowed range).
    static func decode<R: BrotliBitReader>(_ br: inout R) throws -> Int {
        try decodeResult(&br).windowBits
    }

    /// Decode WBITS and the large-window flag from the bit reader.
    static func decodeResult<R: BrotliBitReader>(_ br: inout R) throws -> Result {
        // Read the first bit.
        let first = try br.readBits(1)
        if first == 0 {
            // Pattern "0": WBITS = 16.
            return Result(windowBits: 16, largeWindow: false)
        }
        // Read the next 3 bits.
        let next3 = try br.readBits(3)
        if next3 != 0 {
            // Patterns "0001xxx" through "1111xxx": WBITS = 17 + next3, for
            // next3 in 1..7, giving 18..24. (next3 = 0 is handled below.)
            let wbits = (17 + Int(next3)) & 63
            guard wbits >= 10 && wbits <= 24 else {
                throw BrotliError(
                    offset: br.byteOffset,
                    rule: "RFC 7932 §9.1",
                    message: "window bits \(wbits) outside the range 10..24")
            }
            return Result(windowBits: wbits, largeWindow: false)
        }
        // next3 == 0: read 3 more bits.
        let next3b = try br.readBits(3)
        if next3b == 1 {
            // The escape pattern 0010001: a large-window stream. Read one more
            // bit; 1 is invalid (the reference's DecodeWindowBits).
            let cont = try br.readBits(1)
            guard cont == 0 else {
                throw BrotliError(
                    offset: br.byteOffset,
                    rule: "RFC 7932 §9.1",
                    message: "invalid window-bits pattern (0010001 continuation bit set)")
            }
            // The second 6-bit window-bits field: window 10..30.
            let wbits = Int(try br.readBits(6))
            guard wbits >= 10 && wbits <= 30 else {
                throw BrotliError(
                    offset: br.byteOffset,
                    rule: "RFC 7932 §9.1",
                    message: "large-window bits \(wbits) outside the range 10..30")
            }
            return Result(windowBits: wbits, largeWindow: true)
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
            return Result(windowBits: wbits, largeWindow: false)
        }
        // next3b == 0: WBITS = 17.
        return Result(windowBits: 17, largeWindow: false)
    }
}