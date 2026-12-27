/// The bit reader: reads bits from a byte stream, least-significant bit first
/// within each byte (RFC 7932 §1.5.1). Data elements are packed into bytes in
/// order of increasing bit number within the byte, starting with the least
/// significant bit; integer values are packed starting with their least
/// significant bit, and prefix codes are packed starting with their most
/// significant bit (the reader exposes both, and the prefix-code reader
/// bit-reverses as needed).
///
/// A malformed stream is an error with the byte offset and the rule it breaks,
/// never a crash or a hang (ROADMAP.md). Every read that can run past the end
/// of the input throws `BrotliError` rather than reading garbage.

/// An error in the Brotli stream: the byte offset in the input and the rule it
/// breaks (RFC 7932), never a crash or a hang.
public struct BrotliError: Error, CustomStringConvertible, Equatable {
    /// The byte offset in the input where the problem was found, or nil if the
    /// problem is with the stream as a whole.
    public let offset: Int?
    /// The RFC 7932 section or rule the data breaks.
    public let rule: String
    /// A human-readable description.
    public let message: String

    public init(offset: Int? = nil, rule: String, message: String) {
        self.offset = offset
        self.rule = rule
        self.message = message
    }

    public var description: String {
        if let offset {
            return "Brotli error at offset \(offset) (\(rule)): \(message)"
        }
        return "Brotli error (\(rule)): \(message)"
    }
}

/// A bit reader over a byte buffer. Bits are read least-significant bit first
/// within each byte (RFC 7932 §1.5.1). The reader keeps a 64-bit accumulator
/// and refills it from the input as needed; it never reads past the end of the
/// input.
///
/// The reader tracks two positions:
/// - `readPosition`: the total number of bits consumed from the input so far
///   (read or skipped). This is the "current bit position" for alignment.
/// - `accumulatorBits`: the number of valid bits in the accumulator. The
///   accumulator's low `accumulatorBits` bits are the next `accumulatorBits`
///   input bits, least-significant bit first, starting at input bit
///   `readPosition`.
public struct BitReader {
    /// The input bytes.
    private let bytes: [UInt8]
    /// The total number of bits consumed from the input so far.
    private var consumedBits: Int = 0
    /// The accumulated bits, least-significant bit first.
    private var accumulator: UInt64 = 0
    /// The number of valid bits in the accumulator.
    private var accumulatorBits: Int = 0

    /// Create a bit reader over `bytes`.
    public init(_ bytes: [UInt8]) {
        self.bytes = bytes
    }

    /// The current read position in bits (the number of bits consumed).
    public var readPosition: Int { consumedBits }

    /// Mark the current read position. The one-shot reader never rewinds;
    /// the mark is used only by the streaming driver's command snapshots.
    public func mark() -> Int { readPosition }

    /// Rewind to a position taken with `mark()`. The one-shot reader never
    /// rewinds; this is a no-op (the protocol requires it so the generic
    /// decoders can call it uniformly).
    public mutating func rewind(to position: Int) {}

    /// The byte offset of the next unread bit (the byte containing the next
    /// bit to read, or the end of the input).
    public var byteOffset: Int {
        (consumedBits + 7) / 8
    }

    /// Whether the reader has reached the end of the input (no unread bits).
    public var isAtEnd: Bool {
        consumedBits >= bytes.count * 8
    }

    /// The number of unread bits remaining in the input.
    public var remainingBits: Int {
        bytes.count * 8 - consumedBits
    }

    /// Read `n` bits, least-significant bit first, and return them as an
    /// integer. Throws `BrotliError` if fewer than `n` bits remain. `n` must
    /// be in 1...32.
    public mutating func readBits(_ n: Int) throws -> UInt32 {
        precondition(n >= 1 && n <= 32, "readBits: n must be 1...32")
        try refill(needed: n)
        let value = UInt32(accumulator & ((UInt64(1) << UInt64(n)) - 1))
        dropBits(n)
        return value
    }

    /// Peek at the next `n` bits without consuming them. Throws `BrotliError`
    /// if fewer than `n` bits remain. `n` must be in 1...32.
    public mutating func peekBits(_ n: Int) throws -> UInt32 {
        precondition(n >= 1 && n <= 32, "peekBits: n must be 1...32")
        try refill(needed: n)
        return UInt32(accumulator & ((UInt64(1) << UInt64(n)) - 1))
    }

    /// Peek at the next `n` bits without consuming them, returning the bits that
    /// are available and zero-filling the rest when the input ends. The reference
    /// reads a fixed 16-bit window unmasked (`BrotliGet16BitsUnmasked`), so a
    /// decode near the end of the stream sees zero padding beyond the input rather
    /// than an error; the code-length drop that follows still consumes only the
    /// real bits. `n` must be in 1...32.
    public mutating func peekBitsPadded(_ n: Int) throws -> UInt32 {
        precondition(n >= 1 && n <= 32, "peekBitsPadded: n must be 1...32")
        let available = min(n, remainingBits)
        guard available > 0 else { return 0 }
        try refill(needed: available)
        return UInt32(accumulator & ((UInt64(1) << UInt64(available)) - 1))
    }

    /// Skip `n` bits without returning them. Throws `BrotliError` if fewer
    /// than `n` bits remain.
    public mutating func skipBits(_ n: Int) throws {
        precondition(n >= 0, "skipBits: n must be >= 0")
        guard n > 0 else { return }
        try refill(needed: n)
        dropBits(n)
    }

    /// Advance to the next byte boundary, throwing if the padding bits are not
    /// all zero (RFC 7932 §9.2: fill bits must be zero). Returns the number of
    /// padding bits skipped.
    public mutating func alignToByteBoundary() throws -> Int {
        let pad = (8 - (consumedBits % 8)) % 8
        if pad > 0 {
            let padBits = try readBits(pad)
            if padBits != 0 {
                throw BrotliError(
                    offset: byteOffset,
                    rule: "RFC 7932 §9.2",
                    message: "fill bits before the next byte boundary are not zero")
            }
        }
        return pad
    }

    /// Read `n` bytes (8n bits), byte by byte, in order. Throws `BrotliError`
    /// if fewer than `n` bytes remain.
    public mutating func readBytes(_ n: Int) throws -> [UInt8] {
        var out = [UInt8]()
        out.reserveCapacity(n)
        for _ in 0 ..< n {
            out.append(try UInt8(truncatingIfNeeded: readBits(8)))
        }
        return out
    }

    /// Refill the accumulator so that at least `needed` bits are available, or
    /// throw `BrotliError`. Each refill pulls whole bytes from the input
    /// starting at input bit `readPosition`; the accumulator holds at most 64
    /// bits, so `needed` must be at most 64.
    private mutating func refill(needed: Int) throws {
        while accumulatorBits < needed {
            let inputBit = consumedBits + accumulatorBits
            guard inputBit < bytes.count * 8 else {
                throw BrotliError(
                    offset: byteOffset,
                    rule: "RFC 7932 §1.5.1",
                    message: "input ended with \(needed - accumulatorBits) bit(s) unread")
            }
            let byte = bytes[inputBit / 8]
            accumulator |= UInt64(byte) << UInt64(accumulatorBits)
            accumulatorBits += 8
        }
    }

    /// Drop `n` bits from the accumulator (the caller must have refilled so
    /// that `accumulatorBits >= n`). The dropped bits are consumed, so
    /// `readPosition` advances by `n`.
    private mutating func dropBits(_ n: Int) {
        accumulator >>= UInt64(n)
        accumulatorBits -= n
        consumedBits += n
    }
}