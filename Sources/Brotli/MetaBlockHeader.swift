/// The meta-block header (RFC 7932 §9.2): ISLAST, ISLASTEMPTY, MNIBBLES, MLEN,
/// ISUNCOMPRESSED, and the metadata fields. The meta-block header carries the
/// uncompressed length of the meta-block and flags for empty, uncompressed,
/// and metadata meta-blocks.
///
/// A malformed stream is an error with the byte offset and the rule it breaks,
/// never a crash or a hang (ROADMAP.md).

/// The kind of a meta-block (RFC 7932 §9.2).
public enum MetaBlockKind: Sendable, Equatable {
    /// A normal compressed meta-block.
    case compressed
    /// An uncompressed meta-block (ISUNCOMPRESSED set).
    case uncompressed
    /// A metadata meta-block (MNIBBLES = 0 with metadata).
    case metadata
    /// An empty meta-block (MNIBBLES = 0, no metadata).
    case empty
}

/// The meta-block header (RFC 7932 §9.2).
public struct MetaBlockHeader {
    /// Whether this is the last meta-block (ISLAST).
    public let isLast: Bool
    /// The uncompressed length of the meta-block in bytes (MLEN).
    public let uncompressedLength: Int
    /// The kind of the meta-block.
    public let kind: MetaBlockKind
    /// The number of metadata bytes (for a metadata meta-block).
    public let metadataLength: Int

    public init(isLast: Bool, uncompressedLength: Int, kind: MetaBlockKind,
                metadataLength: Int = 0) {
        self.isLast = isLast
        self.uncompressedLength = uncompressedLength
        self.kind = kind
        self.metadataLength = metadataLength
    }
}

/// The MNIBBLES fixed-length code (RFC 7932 §9.2): the number of nibbles to
/// represent the uncompressed length.
///
///     Value    Bit Pattern
///     -----    -----------
///         0             11
///         4             00
///         5             01
///         6             10
///
/// The code is read as 2 bits, least-significant bit first, and the value is
/// `bits + 4` (so 0b11 = 3 -> 7? No). The reference reads 2 bits and sets
/// `size_nibbles = bits + 4`, with `bits == 3` meaning metadata. So the 2-bit
/// value maps: 0b00 (0) -> 4 nibbles, 0b01 (1) -> 5, 0b10 (2) -> 6, 0b11 (3)
/// -> metadata (MNIBBLES 0).
enum MNIBBLESCode {
    /// Decode MNIBBLES from the bit reader. Returns the number of nibbles
    /// (4, 5, or 6), or nil for a metadata meta-block (the 0b11 pattern).
    /// Throws `BrotliError` if the stream is truncated.
    static func decode<R: BrotliBitReader>(_ br: inout R) throws -> Int? {
        let bits = try br.readBits(2)
        switch bits {
        case 0: return 4
        case 1: return 5
        case 2: return 6
        default: return nil  // 0b11: metadata meta-block
        }
    }
}

/// The variable-length unsigned integer code (RFC 7932 §9.2, the NBLTYPES and
/// NTREES fields), read least-significant bit first.
///
///     Value    Bit Pattern
///     -----    -----------
///         1                0
///         2             0001
///       3..4           x0011
///       5..8          xx0101
///       9..16        xxx0111
///      17..32       xxxx1001
///      33..64      xxxxx1011
///      65..128    xxxxxx1101
///     129..256   xxxxxxx1111
///
/// The reference reads 1 bit; if 0, the value is 0 (which the caller adds 1
/// to, giving 1). If 1, it reads 3 bits; if those are 0, the value is 1 (plus
/// 1 = 2). Otherwise it reads `value` more bits and computes
/// `(1 << value) + bits`.
enum VarLenUint8 {
    /// Decode the variable-length unsigned integer. Throws `BrotliError` if
    /// the stream is truncated.
    static func decode<R: BrotliBitReader>(_ br: inout R) throws -> Int {
        let first = try br.readBits(1)
        if first == 0 {
            return 0
        }
        let next3 = try br.readBits(3)
        if next3 == 0 {
            return 1
        }
        // Read `next3` more bits.
        let value = Int(next3)
        let extra = try br.readBits(value)
        return (1 << value) + Int(extra)
    }
}

/// The meta-block header decoder (RFC 7932 §9.2).
enum MetaBlockHeaderDecoder {
    /// Decode a meta-block header. Throws `BrotliError` on a malformed stream.
    static func decode<R: BrotliBitReader>(_ br: inout R) throws -> MetaBlockHeader {
        // ISLAST.
        let isLastBit = try br.readBits(1)
        let isLast = isLastBit == 1

        // ISLASTEMPTY (only if ISLAST).
        if isLast {
            let isLastEmpty = try br.readBits(1)
            if isLastEmpty == 1 {
                // The stream ends here; the remaining bits in the last byte
                // must be zero.
                return MetaBlockHeader(
                    isLast: true, uncompressedLength: 0, kind: .empty)
            }
        }

        // MNIBBLES.
        let nibbles = try MNIBBLESCode.decode(&br)

        if let nibbles = nibbles {
            // A normal or uncompressed meta-block: read MLEN - 1 in nibbles.
            var mlenMinus1: Int = 0
            for i in 0 ..< nibbles {
                let nibble = try br.readBits(4)
                if i + 1 == nibbles && nibbles > 4 && nibble == 0 {
                    throw BrotliError(
                        offset: br.byteOffset,
                        rule: "RFC 7932 §9.2",
                        message: "exuberrant nibble: the last nibble of a "
                            + "\(nibbles)-nibble length is zero")
                }
                mlenMinus1 |= Int(nibble) << (i * 4)
            }
            let mlen = mlenMinus1 + 1

            // ISUNCOMPRESSED (only if not ISLAST).
            var isUncompressed = false
            if !isLast {
                let uncomprBit = try br.readBits(1)
                isUncompressed = uncomprBit == 1
            }

            let kind: MetaBlockKind = isUncompressed ? .uncompressed : .compressed
            return MetaBlockHeader(
                isLast: isLast, uncompressedLength: mlen, kind: kind)
        }

        // A metadata meta-block (MNIBBLES = 0).
        // Reserved bit, must be zero.
        let reserved = try br.readBits(1)
        if reserved != 0 {
            throw BrotliError(
                offset: br.byteOffset,
                rule: "RFC 7932 §9.2",
                message: "metadata meta-block reserved bit is not zero")
        }
        // MSKIPBYTES.
        let mskipBytes = try br.readBits(2)
        if mskipBytes == 0 {
            // No metadata: an empty meta-block.
            return MetaBlockHeader(
                isLast: isLast, uncompressedLength: 0, kind: .empty)
        }
        // MSKIPLEN - 1 in mskipBytes bytes.
        var mskipLenMinus1: Int = 0
        for i in 0 ..< Int(mskipBytes) {
            let byte = try br.readBits(8)
            if i + 1 == Int(mskipBytes) && mskipBytes > 1 && byte == 0 {
                throw BrotliError(
                    offset: br.byteOffset,
                    rule: "RFC 7932 §9.2",
                    message: "exuberrant metadata byte: the last byte of a "
                        + "\(mskipBytes)-byte metadata length is zero")
            }
            mskipLenMinus1 |= Int(byte) << (i * 8)
        }
        let mskipLen = mskipLenMinus1 + 1
        return MetaBlockHeader(
            isLast: isLast, uncompressedLength: 0, kind: .metadata,
            metadataLength: mskipLen)
    }
}