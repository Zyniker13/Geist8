/// The bit-reader protocol the format decoders read through (M3 step 2).
///
/// Every decoder in the library (the stream header, the meta-block header,
/// the prefix codes, the Huffman tables, the meta-block body) reads bits
/// through this protocol instead of the concrete `BitReader`, so the same
/// decode logic runs over:
///
/// - `BitReader`: the one-shot reader, which assumes the whole input is
///   present and throws `BrotliError` (RFC 7932 §1.5.1) when it runs out.
/// - `StreamBitReader`: the resumable reader for the streaming decoder,
///   which throws `BrotliNeedMoreInputError` when the input has not arrived
///   yet and the `BrotliError` only once the stream is final.
///
/// The protocol's shape is exactly the surface the decoders use: the reads,
/// the peeks, the skip, the byte alignment, and the position reports. No
/// decode logic changed when the decoders moved to the protocol — only the
/// reader's type.

/// A source of least-significant-bit-first bits for the format decoders.
public protocol BrotliBitReader {
    /// The byte offset of the next unread bit (the byte containing the next
    /// bit to read, or the end of the input). Used in error messages.
    var byteOffset: Int { get }

    /// The number of unread bits in the input.
    var remainingBits: Int { get }

    /// The current read position in bits (the number of bits consumed). The
    /// resumable reader's mark/rewind uses it; the one-shot reader never
    /// rewinds, so its mark is only used by the streaming driver's snapshots.
    var readPosition: Int { get }

    /// Read `n` bits, least-significant bit first, and return them as an
    /// integer. `n` must be in 1...32.
    mutating func readBits(_ n: Int) throws -> UInt32

    /// Peek at the next `n` bits without consuming them. `n` must be in
    /// 1...32.
    mutating func peekBits(_ n: Int) throws -> UInt32

    /// Peek at the next `n` bits without consuming them, zero-filling the
    /// bits beyond the end of the input. The reference reads a fixed-width
    /// window unmasked, so the padding at the true stream end is zeros; a
    /// mid-stream pause must NOT be zero-filled (the missing bits may be
    /// data that has not arrived), which is what `StreamBitReader` enforces
    /// and `BitReader` never faces. `n` must be in 1...32.
    mutating func peekBitsPadded(_ n: Int) throws -> UInt32

    /// Skip `n` bits without returning them. `n` must be >= 0.
    mutating func skipBits(_ n: Int) throws

    /// Advance to the next byte boundary, throwing if the padding bits are
    /// not all zero (RFC 7932 §9.2). Returns the number of padding bits
    /// skipped.
    mutating func alignToByteBoundary() throws -> Int

    /// Read `n` bytes (8n bits), byte by byte, in order.
    mutating func readBytes(_ n: Int) throws -> [UInt8]

    /// Mark the current read position (the streaming driver's snapshots and
    /// the resumable reader's mark/rewind use it).
    func mark() -> Int

    /// Rewind to a position taken with `mark()`. The one-shot reader never
    /// rewinds; this is a no-op for it (the protocol requires it so the
    /// generic decoders can call it uniformly).
    mutating func rewind(to position: Int)
}

extension BitReader: BrotliBitReader {}
extension StreamBitReader: BrotliBitReader {}