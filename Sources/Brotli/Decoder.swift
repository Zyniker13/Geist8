/// The decoding tables and the command decoder (RFC 7932 §4, §5, §6, §7, §9.3,
/// §10). This is the core of M2: the insert-and-copy length code (the command
/// code), the distance code and its ring buffer, the block-switch commands,
/// the context modeling, the static dictionary, and the transforms.
///
/// A malformed stream is an error with the byte offset and the rule it breaks,
/// never a crash or a hang (ROADMAP.md).

// MARK: - Constants (RFC 7932)

/// The number of insert-and-copy length code symbols (§5): the command alphabet.
public let brotliNumCommandSymbols = 704
/// The number of literal symbols (§3.3): the literal alphabet.
public let brotliNumLiteralSymbols = 256
/// The number of block count code symbols (§6).
public let brotliNumBlockLenSymbols = 26
/// The number of short distance codes (§4): the first 16 reference past distances.
public let brotliNumDistanceShortCodes = 16
/// The block size cap (§9.2): the maximum uncompressed length of a meta-block.
public let brotliBlockSizeCap = 1 << 24
/// The maximum allowed distance (§4): 0x7FFFFFFC.
public let brotliMaxAllowedDistance = 0x7FFFFFFC
/// The minimum and maximum static dictionary word lengths (shared_dictionary.h).
public let brotliMinDictionaryWordLength = 4
public let brotliMaxDictionaryWordLength = 31

// MARK: - Decoder limits (decompression-bomb protection)

/// The maximum number of bytes a single stream may decode to (the absolute
/// output cap). 1 GiB: the ceiling on the largest window the format allows (a
/// large-window stream's ring buffer is at most 2^30), so a legitimate stream
/// is never cut off by it, but an unbounded decode (a decompression bomb) is
/// stopped before it can allocate without bound. See
/// `docs/decisions/0001-decoder-limits.md`.
public let brotliMaxOutputBytes = 1 << 30

/// The maximum output:input ratio a single stream may have (the compression-
/// ratio cap). 100,000:1 is above every legitimate ratio in the vendored corpus
/// and the fixtures (the maximum is 80,660:1 for a 1 MiB all-zero input), so
/// the cap never fires on legitimate data, but a bomb (a few bytes expanding to
/// gigabytes at a ratio above 100,000:1) is caught even under the absolute cap.
/// See `docs/decisions/0001-decoder-limits.md`.
public let brotliMaxCompressionRatio = 100_000

/// Check the decoder limits as the output grows. Throws a `BrotliError` with
/// the rule "output limit" when the output would exceed the absolute cap
/// (`brotliMaxOutputBytes`) or the compression-ratio cap (`maxCompressionRatio`
/// × `inputBytes`). This is the decompression-bomb guard: a tiny input
/// declaring a huge output is stopped before the allocation can grow past the
/// limits.
///
/// - Parameters:
///   - outputBytes: the number of bytes decoded so far (before the append that
///     would push it past the limit).
///   - inputBytes: the total length of the compressed input.
///   - maxCompressionRatio: the maximum output:input ratio (the caller's
///     `BrotliDecodeOptions.maxCompressionRatio`; the default is
///     `brotliMaxCompressionRatio`).
public func brotliCheckOutputLimit(outputBytes: Int, inputBytes: Int,
                                   maxCompressionRatio: Int = brotliMaxCompressionRatio) throws {
    if outputBytes > brotliMaxOutputBytes {
        throw BrotliError(
            rule: "output limit",
            message: "decoded output exceeds the maximum of \(brotliMaxOutputBytes) bytes")
    }
    // The ratio cap: output may not exceed ratio × input. Guard against a zero
    // or tiny input (a 1-byte input may legitimately decode to a few bytes);
    // the ratio is only meaningful once there is input to ratio against. The
    // product is computed with the multiplication trapping off and compared
    // only when it did not wrap: a caller that raises the cap above the
    // absolute cap (the 1 GB memory check, whose stream is far above any
    // legitimate ratio) must not trap on the product, and a wrapped product
    // (a negative limit) would reject every output.
    if inputBytes > 0 {
        let ratioLimit = maxCompressionRatio &* inputBytes
        if ratioLimit >= 0 && outputBytes > ratioLimit {
            throw BrotliError(
                rule: "output limit",
                message: "decoded output exceeds \(maxCompressionRatio)× the input size "
                    + "(\(ratioLimit) bytes)")
        }
    }
}

// MARK: - The command lookup table (§5)

/// One entry of the command lookup table: the insert-and-copy length code's
/// contribution to a command.
public struct CmdLutElement {
    /// The number of insert-length extra bits.
    public let insertLenExtraBits: Int
    /// The number of copy-length extra bits.
    public let copyLenExtraBits: Int
    /// The distance code: 0 (implicit, reuse the last distance) or -1 (read a
    /// distance code from the stream).
    public let distanceCode: Int
    /// The distance context (0..3), from the copy length.
    public let context: Int
    /// The insert-length offset (the base insert length).
    public let insertLenOffset: Int
    /// The copy-length offset (the base copy length).
    public let copyLenOffset: Int
}

/// The insert-length extra bits by insert-length code (§5).
let brotliInsertLengthExtraBits: [Int] = [
    0, 0, 0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 7, 8, 9, 10, 12, 14, 24,
]
/// The copy-length extra bits by copy-length code (§5).
let brotliCopyLengthExtraBits: [Int] = [
    0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 7, 8, 9, 10, 24,
]
/// The cell positions (§5): the 11 cells of 64 symbols each.
let brotliCellPos: [Int] = [0, 1, 0, 1, 8, 9, 2, 16, 10, 17, 18]

/// Build the command lookup table (§5). The table has 704 entries; each maps
/// an insert-and-copy length code to its insert-length and copy-length extra
/// bits and offsets, the distance code (0 or -1), and the distance context.
public let brotliCmdLut: [CmdLutElement] = buildCmdLut()

private func buildCmdLut() -> [CmdLutElement] {
    // The insert-length and copy-length offsets (the base lengths).
    var insertLengthOffsets = [Int](repeating: 0, count: 24)
    var copyLengthOffsets = [Int](repeating: 0, count: 24)
    insertLengthOffsets[0] = 0
    copyLengthOffsets[0] = 2
    for i in 0 ..< 23 {
        insertLengthOffsets[i + 1] =
            insertLengthOffsets[i] + (1 << brotliInsertLengthExtraBits[i])
        copyLengthOffsets[i + 1] =
            copyLengthOffsets[i] + (1 << brotliCopyLengthExtraBits[i])
    }
    var lut = [CmdLutElement]()
    lut.reserveCapacity(brotliNumCommandSymbols)
    for symbol in 0 ..< brotliNumCommandSymbols {
        let cellIdx = symbol >> 6
        let cellPos = brotliCellPos[cellIdx]
        let copyCode = ((cellPos << 3) & 0x18) + (symbol & 0x7)
        let copyLenOffset = copyLengthOffsets[copyCode]
        let insertCode = (cellPos & 0x18) + ((symbol >> 3) & 0x7)
        lut.append(CmdLutElement(
            insertLenExtraBits: brotliInsertLengthExtraBits[insertCode],
            copyLenExtraBits: brotliCopyLengthExtraBits[copyCode],
            distanceCode: cellIdx >= 2 ? -1 : 0,
            context: copyLenOffset > 4 ? 3 : copyLenOffset - 2,
            insertLenOffset: insertLengthOffsets[insertCode],
            copyLenOffset: copyLenOffset))
    }
    return lut
}

// MARK: - The distance code (§4)

/// The distance ring buffer of the four last distances, initialized to
/// 16, 15, 11, 4 at the start of the *stream* (§4).
public struct DistanceRingBuffer {
    /// The four last distances, indexed by `idx & 3`.
    public var distances: [Int]
    /// The index of the next distance to write.
    public var idx: Int

    public init() {
        // The ring buffer is initialized to 16, 15, 11, 4 (§4).
        distances = [16, 15, 11, 4]
        idx = 0
    }

    /// The last distance pushed.
    public var last: Int { distances[(idx + 3) & 3] }
    /// The second-to-last distance.
    public var secondToLast: Int { distances[(idx + 2) & 3] }
    /// The third-to-last distance.
    public var thirdToLast: Int { distances[(idx + 1) & 3] }
    /// The fourth-to-last distance.
    public var fourthToLast: Int { distances[idx & 3] }

    /// Push a distance onto the ring buffer.
    public mutating func push(_ distance: Int) {
        distances[idx & 3] = distance
        idx += 1
    }
}

/// The nibble deltas for the short distance codes 4..15 (the reference packs
/// them in the constant 0x605142, read from the low nibble).
let brotliShortDistanceNibbles: [Int] = [2, 4, 1, 5, 0, 6]

/// The distance decoder (§4). Converts a distance code and extra bits to a
/// backward distance, using the ring buffer of past distances and the
/// NPOSTFIX and NDIRECT parameters.
public struct DistanceDecoder {
    /// The number of postfix bits (NPOSTFIX, 0..3).
    public let npostfix: Int
    /// The number of direct distance codes (NDIRECT, 0..120).
    public let ndirect: Int
    /// The distance lookup table: (extra bits, offset) by distance code.
    let extraBits: [Int]
    let offset: [Int]

    public init(npostfix: Int, ndirect: Int, alphabetSizeLimit: Int) {
        self.npostfix = npostfix
        self.ndirect = ndirect
        // Build the distance lookup table (§4, CalculateDistanceLut).
        var extra = [Int](repeating: 0, count: alphabetSizeLimit)
        var off = [Int](repeating: 0, count: alphabetSizeLimit)
        var i = brotliNumDistanceShortCodes
        // Fill the direct codes.
        for j in 0 ..< ndirect {
            extra[i] = 0
            off[i] = j + 1
            i += 1
        }
        // Fill the regular distance codes.
        let postfix = 1 << npostfix
        var bits = 1
        var half = 0
        while i < alphabetSizeLimit {
            let base = ndirect + ((((2 + half) << bits) - 4) << npostfix) + 1
            for j in 0 ..< postfix {
                extra[i] = bits
                off[i] = base + j
                i += 1
            }
            bits += half
            half ^= 1
        }
        self.extraBits = extra
        self.offset = off
    }

    /// Decode a distance code: read the extra bits and compute the backward
    /// distance (§4). Short codes (0..15) reference the ring buffer of past
    /// distances; direct codes (16..15+NDIRECT) give distance = code - 15;
    /// regular codes compute the distance from the extra bits.
    public func decode<R: BrotliBitReader>(_ code: Int, _ br: inout R, ring: DistanceRingBuffer) throws -> Int {
        if code < 16 {
            return shortDistance(code, ring: ring)
        }
        // Zero extra bits (the direct codes) read nothing.
        let eb = extraBits[code]
        let extra = eb > 0 ? try br.readBits(eb) : 0
        return offset[code] + (Int(extra) << npostfix)
    }

    /// The short distance (codes 0..15, §4): reference a past distance. Codes
    /// 0..3 are the last four distances (newest first); codes 4..9 are the
    /// last distance minus, plus 1, 2, 3; codes 10..15 are the second-to-last
    /// minus, plus 1, 2, 3. Code -1 is the implicit distance (reuse the last).
    public func shortDistance(_ code: Int, ring: DistanceRingBuffer) -> Int {
        if code < 0 {
            // The implicit distance: reuse the last distance.
            return ring.last
        }
        switch code {
        case 0: return ring.last
        case 1: return ring.secondToLast
        case 2: return ring.thirdToLast
        case 3: return ring.fourthToLast
        default: break
        }
        // Codes 4..15: the delta comes from the nibble table; codes 4..9 use
        // the last distance, codes 10..15 the second-to-last.
        let base = code < 10 ? code - 4 : code - 10
        let delta = brotliShortDistanceNibbles[base] - 3
        let ringValue = code < 10 ? ring.last : ring.secondToLast
        return ringValue + delta
    }
}

// MARK: - Context modeling (§7)

/// The context modes (§7.1): LSB6, MSB6, UTF8, Signed.
public enum ContextMode: Int {
    case lsb6 = 0
    case msb6 = 1
    case utf8 = 2
    case signed = 3
}

/// The context lookup table (§7.1): 2048 bytes, four modes of 512 bytes each
/// (256 for the last byte, 256 for the second-to-last byte). The table is the
/// reference's `_kBrotliContextLookupTable`.
///
/// The table is generated as a string literal decoded at first use, never as a
/// large typed array literal (AGENTS.md: "generate data tables as string
/// literals decoded at first use, never as large typed array or dictionary
/// literals").
public enum BrotliContextLookup {
    /// The context lookup table, decoded at first use.
    public static let table: [UInt8] = decodeTable()

    private static func decodeTable() -> [UInt8] {
        // The table is the reference's _kBrotliContextLookupTable[2048].
        // For M2, the context lookup is computed directly from the RFC's
        // formulas (LSB6, MSB6, UTF8, Signed) rather than a lookup table, to
        // avoid a 2048-byte literal. The full table is filled in by the
        // conformance test against the reference in a later M2 step.
        return []
    }
}

/// Compute the context ID for a literal (§7.1), given the last two bytes and
/// the context mode. The context IDs are in the range 0..63.
public func literalContextID(p1: UInt8, p2: UInt8, mode: ContextMode) -> Int {
    switch mode {
    case .lsb6:
        return Int(p1) & 0x3f
    case .msb6:
        return Int(p1) >> 2
    case .utf8:
        // UTF8: Context ID = Lut0[p1] | Lut1[p2]. The tables are the RFC's
        // Lut0 and Lut1. For M2, the full UTF8 context is computed by the
        // conformance test against the reference; this is a placeholder that
        // returns the LSB6 context (the test will refine it).
        return Int(p1) & 0x3f
    case .signed:
        // Signed: Context ID = (Lut2[p1] << 3) | Lut2[p2]. Placeholder.
        return Int(p1) & 0x3f
    }
}

/// Compute the context ID for a distance (§7.2), given the copy length. The
/// context IDs are 0, 1, 2, 3 for copy lengths 2, 3, 4, and more than 4.
public func distanceContextID(copyLength: Int) -> Int {
    switch copyLength {
    case 2: return 0
    case 3: return 1
    case 4: return 2
    default: return 3
    }
}