/// A resumable bit reader for the streaming decoder (M3): input arrives in
/// chunks, and a read that would go past the end of the input while the
/// stream is not yet final throws `BrotliNeedMoreInputError`, so the driver
/// can wait for the next chunk and resume exactly where it stopped.
///
/// The one-shot `BitReader` assumes the whole input is present; this reader
/// assumes the input arrives. Both read bits least-significant bit first from
/// a 64-bit accumulator, and both track the consumed-bit position
/// separately from the buffered-bit count (see the BitReader notes in the
/// skill).
///
/// The zero-fill rule differs deliberately from the one-shot reader: the
/// reference reads a fixed-width window unmasked (`BrotliGet16BitsUnmasked`),
/// so near the END of the stream a padded peek sees zeros beyond the input.
/// Mid-stream, however, running out of input means "wait for more", never
/// "treat the missing bits as zero" — zero-filling before the final chunk
/// would decode garbage symbols instead of pausing. So `peekBitsPadded`
/// zero-fills only once the stream is final.

// MARK: - The need-more signal

/// The signal that the decoder needs more input before it can continue:
/// a read reached the end of the input and the stream is not final. The
/// driver catches this and waits for the next `update`; it is never a
/// stream error.
public struct BrotliNeedMoreInputError: Error, Equatable {
    public init() {}
}

// MARK: - The resumable bit reader

/// A bit reader over input that arrives in chunks.
public struct StreamBitReader {
    /// The input bytes pushed so far.
    private var bytes: [UInt8] = []
    /// The total number of bits consumed from the input so far.
    private var consumedBits: Int = 0
    /// The accumulated bits, least-significant bit first.
    private var accumulator: UInt64 = 0
    /// The number of valid bits in the accumulator.
    private var accumulatorBits: Int = 0
    /// Whether the final chunk has been pushed (no more input will arrive).
    private var isFinal: Bool = false

    /// Create an empty resumable reader.
    public init() {}

    /// The number of input bytes pushed so far.
    public var pushedBytes: Int { bytes.count }

    /// The current read position in bits (the number of bits consumed).
    public var readPosition: Int { consumedBits }

    /// Mark the current read position so the section can be restarted with
    /// `rewind(to:)` (the state machine uses this to restart a parse section
    /// that a need-more paused mid-way: the section's partially-consumed
    /// fields are re-read from the mark once the next chunk arrives).
    ///
    /// The mark is only valid while the pushed input is retained: the reader
    /// never discards input before a mark taken earlier, so a rewind to any
    /// earlier mark re-derives the same bits.
    public func mark() -> Int { readPosition }

    /// Rewind to a position taken with `mark()`. The accumulator is rebuilt
    /// from the retained input so the reader is exactly as it was at the
    /// mark: the byte containing the mark is re-pulled and masked to the
    /// mark's bit-in-byte offset, and the following bytes are pulled whole
    /// (up to the 64-bit accumulator's capacity), so the refill invariant
    /// (`consumedBits + accumulatorBits` byte-aligned) holds after the
    /// rewind even at a mid-byte mark.
    public mutating func rewind(to position: Int) {
        precondition(position >= 0 && position <= consumedBits,
            "rewind: position must be a past mark")
        consumedBits = position
        accumulator = 0
        accumulatorBits = 0
        // Re-pull the byte containing the mark, masked to the mark's offset.
        // After the mask the absolute position is byte-aligned at the next
        // byte (position + (8 - shift) = (position / 8 + 1) * 8), so the
        // refill invariant (readPosition + accumulatorBits byte-aligned)
        // holds and refill pulls the following whole bytes on demand.
        //
        // The rebuild must NOT pre-load past the 64-bit accumulator: a
        // pre-load loop that pulls whole bytes until accumulatorBits >= 64
        // overflows on the last pull (shifting a byte in at offset 59 loses
        // its top bits), silently dropping input bits and corrupting every
        // later read — the reader then returns zeros for the lost range
        // instead of the stream's bits.
        let byteIndex = position / 8
        let shift = position % 8
        if byteIndex < bytes.count {
            accumulator = UInt64(bytes[byteIndex]) >> UInt64(shift)
            accumulatorBits = 8 - Int(shift)
        }
    }

    /// Whether the final chunk has been pushed.
    public var isFinalPushed: Bool { isFinal }

    /// The byte offset of the next unread bit (the byte containing the next
    /// bit to read, or the end of the input).
    public var byteOffset: Int { (consumedBits + 7) / 8 }

    /// The number of unread bits in the pushed input.
    public var remainingBits: Int { bytes.count * 8 - consumedBits }

    /// Push a chunk of input. The chunk is appended after everything read
    /// so far; no state is lost by pushing while bits sit in the
    /// accumulator.
    public mutating func push(_ chunk: [UInt8]) {
        bytes.append(contentsOf: chunk)
    }

    /// Discard input before the bit position `position`, dropping the prefix
    /// of the backing array. The driver calls this once a parse section is
    /// complete and no mark below `position` can be rewound to again, so the
    /// reader's memory stays bounded (window + one meta-block of working
    /// state) no matter how much input arrives.
    ///
    /// `position` must be a byte-aligned bit position at or below the current
    /// read position: only consumed input is discarded, so the bits the
    /// accumulator holds (from `readPosition` up) are never dropped, and
    /// every mark the driver may rewind to must be at or above `position`.
    public mutating func discardUpTo(_ position: Int) {
        precondition(position >= 0 && position % 8 == 0 && position <= consumedBits,
            "discardUpTo: position must be a byte-aligned consumed bit position")
        let byteIndex = position / 8
        if byteIndex > 0 {
            bytes.removeFirst(byteIndex)
            consumedBits -= byteIndex * 8
        }
    }

    /// Mark the input final: no more bytes will arrive. Reads past the end
    /// after this point are the stream-end errors the one-shot reader
    /// reports (RFC 7932 §1.5.1), and padded peeks zero-fill.
    public mutating func setFinal() {
        isFinal = true
    }

    /// Read `n` bits, least-significant bit first, and return them as an
    /// integer. Throws `BrotliNeedMoreInputError` if fewer than `n` bits are
    /// available and the stream is not final; throws `BrotliError` (RFC 7932
    /// §1.5.1) if fewer than `n` bits are available and the stream is final.
    /// `n` must be in 1...32.
    public mutating func readBits(_ n: Int) throws -> UInt32 {
        precondition(n >= 1 && n <= 32, "readBits: n must be 1...32")
        try refill(needed: n)
        let value = UInt32(accumulator & ((UInt64(1) << UInt64(n)) - 1))
        dropBits(n)
        return value
    }

    /// Peek at the next `n` bits without consuming them. Throws
    /// `BrotliNeedMoreInputError` if fewer than `n` bits are available and
    /// the stream is not final; throws `BrotliError` (RFC 7932 §1.5.1) if
    /// fewer than `n` bits are available and the stream is final. `n` must
    /// be in 1...32.
    public mutating func peekBits(_ n: Int) throws -> UInt32 {
        precondition(n >= 1 && n <= 32, "peekBits: n must be 1...32")
        try refill(needed: n)
        return UInt32(accumulator & ((UInt64(1) << UInt64(n)) - 1))
    }

    /// Peek at the next `n` bits without consuming them, zero-filling the
    /// bits beyond the end of the input — but ONLY once the stream is final
    /// (the reference reads a fixed-width window unmasked, so the padding at
    /// the true stream end is zeros). Mid-stream, a peek that would run past
    /// the end throws `BrotliNeedMoreInputError`: the missing bits may be
    /// real data that has not arrived yet. `n` must be in 1...32.
    public mutating func peekBitsPadded(_ n: Int) throws -> UInt32 {
        precondition(n >= 1 && n <= 32, "peekBitsPadded: n must be 1...32")
        let available = min(n, bytes.count * 8 - consumedBits)
        if available < n {
            guard isFinal else {
                throw BrotliNeedMoreInputError()
            }
            guard available > 0 else { return 0 }
            try refill(needed: available)
            return UInt32(accumulator & ((UInt64(1) << UInt64(available)) - 1))
        }
        try refill(needed: n)
        return UInt32(accumulator & ((UInt64(1) << UInt64(n)) - 1))
    }

    /// Skip `n` bits without returning them. Throws `BrotliNeedMoreInputError`
    /// if fewer than `n` bits are available and the stream is not final.
    /// `n` must be >= 0.
    public mutating func skipBits(_ n: Int) throws {
        precondition(n >= 0, "skipBits: n must be >= 0")
        guard n > 0 else { return }
        try refill(needed: n)
        dropBits(n)
    }

    /// Advance to the next byte boundary, throwing if the padding bits are
    /// not all zero (RFC 7932 §9.2: fill bits must be zero). Returns the
    /// number of padding bits skipped. Throws `BrotliNeedMoreInputError` if
    /// the padding bits have not arrived yet.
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

    /// Read `n` bytes (8n bits), byte by byte, in order. Throws
    /// `BrotliNeedMoreInputError` if fewer than `n` bytes are available and
    /// the stream is not final.
    public mutating func readBytes(_ n: Int) throws -> [UInt8] {
        var out = [UInt8]()
        out.reserveCapacity(n)
        for _ in 0 ..< n {
            out.append(try UInt8(truncatingIfNeeded: readBits(8)))
        }
        return out
    }

    /// Refill the accumulator so that at least `needed` bits are available,
    /// or throw. Mid-stream, running out of input throws
    /// `BrotliNeedMoreInputError`; at the final end it throws the RFC 7932
    /// §1.5.1 stream-end error.
    ///
    /// The invariant: accumulator bit `i` is absolute bit `readPosition + i`,
    /// and `consumedBits + accumulatorBits` is always byte-aligned (refill
    /// adds whole bytes; `rewind` rebuilds the accumulator to the mark's
    /// offset). So each pulled byte lands whole at `accumulatorBits`.
    private mutating func refill(needed: Int) throws {
        while accumulatorBits < needed {
            let startBit = consumedBits + accumulatorBits
            guard startBit < bytes.count * 8 else {
                if isFinal {
                    throw BrotliError(
                        offset: byteOffset,
                        rule: "RFC 7932 §1.5.1",
                        message: "input ended with \(needed - accumulatorBits) bit(s) unread")
                }
                throw BrotliNeedMoreInputError()
            }
            let byteIndex = startBit / 8
            let bitInByte = startBit % 8
            let byte = UInt64(bytes[byteIndex])
            if bitInByte == 0 {
                accumulator |= byte << UInt64(accumulatorBits)
                accumulatorBits += 8
            } else {
                // The byte's first `bitInByte` bits are consumed (below the
                // read position); place the remaining bits.
                accumulator |= (byte >> UInt64(bitInByte)) << UInt64(accumulatorBits)
                accumulatorBits += 8 - bitInByte
            }
        }
    }

    /// Drop `n` bits from the accumulator (the caller must have refilled so
    /// that `accumulatorBits >= n`).
    private mutating func dropBits(_ n: Int) {
        accumulator >>= UInt64(n)
        accumulatorBits -= n
        consumedBits += n
    }
}