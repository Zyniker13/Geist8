/// The meta-block body (RFC 7932 §6, §7, §9.2): the ring buffer, the
/// block-switch commands, the literal/distance/command decoding loop, and
/// the static dictionary. This is the core of M2: it turns a compressed
/// meta-block into its uncompressed bytes.
///
/// A malformed stream is an error with the byte offset and the rule it
/// breaks, never a crash or a hang (ROADMAP.md).


// MARK: - Block-length prefix ranges (§9.2)

/// The block-length prefix ranges: (offset, nbits) by block-length symbol
/// (the reference's `_kBrotliPrefixCodeRanges`).
public let brotliBlockLengthPrefixOffsets: [Int] = [
    1, 5, 9, 13, 17, 25, 33, 41, 49, 65, 81, 97, 113, 145, 177, 209,
    241, 305, 369, 497, 753, 1265, 2289, 4337, 8433, 16625,
]
public let brotliBlockLengthPrefixNbits: [Int] = [
    2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5,
    6, 6, 7, 8, 9, 10, 11, 12, 13, 24,
]

// MARK: - The ring buffer (§9.2)

/// The ring buffer state: the buffer, its size, the mask, the position, and
/// the number of round trips (the reference's ring-buffer fields).
public struct RingBuffer {
    /// The buffer.
    public var buffer: [UInt8]
    /// The buffer size (a power of two).
    public var size: Int
    /// The mask (size - 1).
    public var mask: Int
    /// The write position.
    public var pos: Int
    /// The number of times the buffer has wrapped.
    public var roundTrips: Int

    public init(size: Int) {
        self.buffer = [UInt8](repeating: 0, count: size)
        self.size = size
        self.mask = size - 1
        self.pos = 0
        self.roundTrips = 0
    }

    /// Write a byte at the current position and advance.
    public mutating func write(_ byte: UInt8) {
        buffer[pos & mask] = byte
        pos += 1
        if pos >= size {
            pos = 0
            roundTrips += 1
        }
    }

    /// Read the byte at `offset` bytes before the current position.
    public func read(back offset: Int) -> UInt8 {
        buffer[(pos - offset) & mask]
    }

    /// Copy `length` bytes from `distance` bytes back to the current
    /// position (the LZ77 copy, handling overlap).
    public mutating func copyBack(distance: Int, length: Int) {
        for _ in 0 ..< length {
            let byte = read(back: distance)
            write(byte)
        }
    }
}

// MARK: - The meta-block body

/// The meta-block body decoder: decodes a compressed meta-block into its
/// uncompressed bytes.
public struct MetaBlockBodyDecoder {
    /// The window bits (the ring buffer size is 1 << windowBits).
    public let windowBits: Int
    /// The maximum backward distance (the ring buffer size - 16).
    public let maxBackwardDistance: Int
    /// The number of block types for literals, commands, and distances
    /// (mutable during decoding: the block switches update them).
    public var numBlockTypes: [Int]
    /// The context modes (one per literal block type).
    public let contextModes: [Int]
    /// The context map (one tree index per literal context).
    public let contextMap: [UInt8]
    /// The distance context map (one tree index per distance context).
    public let distContextMap: [UInt8]
    /// The literal Huffman tree group.
    public let literalGroup: HuffmanTreeGroupData
    /// The insert-and-copy Huffman tree group.
    public let commandGroup: HuffmanTreeGroupData
    /// The distance Huffman tree group.
    public let distanceGroup: HuffmanTreeGroupData
    /// The number of literal trees.
    public let numLiteralHtrees: Int
    /// The number of distance trees.
    public let numDistHtrees: Int
    /// The distance postfix bits (NPOSTFIX).
    public let distancePostfixBits: Int
    /// The number of direct distance codes (NDIRECT).
    public let numDirectDistanceCodes: Int
    /// The block-type trees (one per tree type; nil if the tree type has
    /// one block type).
    public let blockTypeTrees: [BrotliHuffmanTable?]
    /// The block-length trees (one per tree type; nil if the tree type has
    /// one block type).
    public let blockLenTrees: [BrotliHuffmanTable?]
    /// The block lengths (the remaining bytes in the current block, per
    /// tree type).
    public var blockLengths: [Int]

    // MARK: Resumable body state (M3)
    //
    // The body loop's mutable state lives in the struct (not in locals) so a
    // need-more pause mid-meta-block resumes exactly where it stopped: the
    // driver catches `BrotliNeedMoreInputError`, waits for the next chunk, and
    // calls `decode` again, which re-enters the loop from this state. The
    // one-shot path (BitReader) never pauses, so it runs the loop to
    // completion in one call, byte-identically.

    /// The block-type ring buffers (two per tree type: [previous, current]).
    private var blockTypeRB: [[Int]] = [[1, 0], [1, 0], [1, 0]]
    /// The current command tree (re-selected on every command-block switch).
    private var commandTree: BrotliHuffmanTable?
    /// The distance context map slice offset (blockTypeRB[2][1] << 2).
    private var distContextMapSliceOffset: Int = 0
    /// The last two bytes written (for the literal context).
    private var p1: UInt8 = 0
    private var p2: UInt8 = 0
    /// The remaining uncompressed length of the current meta-block.
    private var remaining: Int = 0
    /// The distance decoder (built once at body start).
    private var distanceDecoderStorage: DistanceDecoder?
    /// Whether the body has been started (state initialized).
    private var bodyStarted: Bool = false
    /// Whether the body has run to completion (idempotent re-entry).
    private var bodyFinished: Bool = false

    public init(windowBits: Int, numBlockTypes: [Int], contextModes: [Int],
                contextMap: [UInt8], distContextMap: [UInt8],
                literalGroup: HuffmanTreeGroupData,
                commandGroup: HuffmanTreeGroupData,
                distanceGroup: HuffmanTreeGroupData,
                numLiteralHtrees: Int, numDistHtrees: Int,
                distancePostfixBits: Int, numDirectDistanceCodes: Int,
                blockTypeTrees: [BrotliHuffmanTable?],
                blockLenTrees: [BrotliHuffmanTable?],
                blockLengths: [Int]) {
        self.windowBits = windowBits
        self.maxBackwardDistance = (1 << windowBits) - 16
        self.numBlockTypes = numBlockTypes
        self.contextModes = contextModes
        self.contextMap = contextMap
        self.distContextMap = distContextMap
        self.literalGroup = literalGroup
        self.commandGroup = commandGroup
        self.distanceGroup = distanceGroup
        self.numLiteralHtrees = numLiteralHtrees
        self.numDistHtrees = numDistHtrees
        self.distancePostfixBits = distancePostfixBits
        self.numDirectDistanceCodes = numDirectDistanceCodes
        self.blockTypeTrees = blockTypeTrees
        self.blockLenTrees = blockLenTrees
        self.blockLengths = blockLengths
    }

    /// Decode the meta-block body into `output` (which must have room for
    /// `uncompressedLength` bytes). The ring buffer, the distance ring buffer,
    /// and the max_distance high-water mark persist across meta-blocks (the
    /// reference's s->pos, ringbuffer, dist_rb, and max_distance are decoder
    /// state reset only at init), so they are passed in by reference and mutated.
    /// Throws `BrotliError` on a malformed stream.
    ///
    /// Resumable (M3): the loop's mutable state lives in the struct, so a
    /// `BrotliNeedMoreInputError` pause mid-meta-block resumes exactly where
    /// it stopped on the next call (the one-shot reader never pauses, so it
    /// runs the loop to completion in one call). A completed body is
    /// idempotent: re-entry after `bodyFinished` returns immediately.
    public mutating func decode<R: BrotliBitReader>(_ br: inout R, ring: inout RingBuffer,
                         distRing: inout DistanceRingBuffer,
                         maxDistance: inout Int,
                         uncompressedLength: Int, output: inout [UInt8],
                         checkLimits: (Int) throws -> Void) throws {
        // Start the body on the first call: initialize the loop state from
        // the pre-read trees. (The one-shot path and the streaming driver
        // both create a fresh MetaBlockBodyDecoder per compressed meta-block.)
        if !bodyStarted {
            bodyStarted = true
            commandTree = commandGroup.htrees[blockTypeRB[1][1]]
            distContextMapSliceOffset = blockTypeRB[2][1] << 2
            remaining = uncompressedLength
            // The distance decoder. The lookup table is filled only up to the
            // distance group's alphabet size limit (the reference's
            // CalculateDistanceLut loops while i < alphabet_size_limit); for a
            // large-window stream that limit is the code limit, not the max.
            distanceDecoderStorage = DistanceDecoder(
                npostfix: distancePostfixBits, ndirect: numDirectDistanceCodes,
                alphabetSizeLimit: distanceGroup.alphabetSizeLimit)
            output.reserveCapacity(uncompressedLength)
        }
        guard !bodyFinished else { return }
        let distanceDecoder = distanceDecoderStorage!
        // The meta-block body loop (the reference's ProcessCommands).
        while remaining > 0 {
            // CommandBegin: if the command block is exhausted, switch.
            if blockLengths[1] == 0 {
                try decodeBlockSwitch(&br, treeType: 1, blockTypeTrees: blockTypeTrees,
                                      blockLenTrees: blockLenTrees, blockLength: &blockLengths,
                                      blockTypeRB: &blockTypeRB)
                commandTree = commandGroup.htrees[blockTypeRB[1][1]]
                continue
            }
            // A command is ATOMIC: a need-more pause anywhere inside it
            // restores EVERY piece of mutable state the command touched (the
            // reader, the output, the ring buffer, the distance ring buffer,
            // the block lengths, the block-type ring buffers, the context
            // bytes, the remaining length, and the max_distance mark) to the
            // pre-command snapshot, and the command is re-run from the mark
            // on resume. Without this, a pause mid-command would resume the
            // loop at the wrong reader position with half-applied state and
            // decode garbage.
            let snapBr = br.mark()
            let snapOutputCount = output.count
            let snapRingPos = ring.pos
            let snapRingRoundTrips = ring.roundTrips
            let snapDistIdx = distRing.idx
            let snapDistances = distRing.distances
            let snapBlockLengths = blockLengths
            let snapBlockTypeRB = blockTypeRB
            let snapP1 = p1
            let snapP2 = p2
            let snapDistSlice = distContextMapSliceOffset
            let snapRemaining = remaining
            let snapMaxDistance = maxDistance
            // The snapshot reads and the mutating call must not overlap: the
            // snapshot values are read into locals (above), and the call
            // takes `self` mutably. Copy the inout arguments to locals so
            // the call's exclusive access does not overlap the snapshot
            // reads (the Swift exclusivity check flags `&ring` etc. while
            // `self` is being mutated).
            var ringCopy = ring
            var distRingCopy = distRing
            var maxDistanceCopy = maxDistance
            var outputCopy = output
            var remainingCopy = remaining
            do {
                try runCommand(&br, ring: &ringCopy, distRing: &distRingCopy,
                               maxDistance: &maxDistanceCopy,
                               distanceDecoder: distanceDecoder,
                               output: &outputCopy, remaining: &remainingCopy,
                               checkLimits: checkLimits)
            } catch is BrotliNeedMoreInputError {
                // Restore the pre-command state and re-run the command on
                // the next call. The copies (ringCopy, distRingCopy,
                // outputCopy, remainingCopy, maxDistanceCopy) hold the
                // command's partial state; the restore puts the originals
                // back to the snapshot.
                br.rewind(to: snapBr)
                output.removeLast(output.count - snapOutputCount)
                ring.pos = snapRingPos
                ring.roundTrips = snapRingRoundTrips
                distRing.idx = snapDistIdx
                distRing.distances = snapDistances
                blockLengths = snapBlockLengths
                blockTypeRB = snapBlockTypeRB
                p1 = snapP1
                p2 = snapP2
                distContextMapSliceOffset = snapDistSlice
                remaining = snapRemaining
                maxDistance = snapMaxDistance
                throw BrotliNeedMoreInputError()
            }
            // The command completed: move the copies back to the originals.
            ring = ringCopy
            distRing = distRingCopy
            maxDistance = maxDistanceCopy
            output = outputCopy
            remaining = remainingCopy
        }
        // The reference's METABLOCK_DONE check (decode.c:2866): a meta-block
        // that produced more bytes than it declared (remaining < 0) is a
        // format error. The dictionary path uses the unclamped copy length,
        // so a dictionary reference near the end of a meta-block can push the
        // remaining length below zero.
        if remaining < 0 {
            throw BrotliError(
                rule: "RFC 7932 §9.2",
                message: "meta-block produced more than its declared length")
        }
        bodyFinished = true
    }

    /// Run one command (read command → literals → distance → copy): the
    /// reference's ProcessCommands inner loop for a single command. The
    /// caller (the body's `decode`) snapshots the mutable state before this
    /// and restores it on a need-more pause, so the command is atomic.
    private mutating func runCommand<R: BrotliBitReader>(
        _ br: inout R, ring: inout RingBuffer, distRing: inout DistanceRingBuffer,
        maxDistance: inout Int, distanceDecoder: DistanceDecoder,
        output: inout [UInt8], remaining: inout Int,
        checkLimits: (Int) throws -> Void
    ) throws {
        // Read the command. The command tree is always selected (at body
        // start and on every command-block switch), so the unwrap holds.
        let (insertLength, copyLength, distanceCode, distanceContext) =
            try readCommand(&br, commandTree: commandTree!)
        blockLengths[1] -= 1
        // The reference limits the insert and copy to the remaining length:
        // the meta-block ends when the remaining length reaches zero. The
        // insert accounts for the literals (the reference decrements the
        // remaining length by the insert, not by each literal).
        let insert = min(insertLength, remaining)
        remaining -= insert
        // The reference re-reads p1 and p2 from the ring buffer at the start
        // of every literal loop (decode.c:2109-2110), so they are current
        // after every command, not just the literals.
        updateContextBytes(ring, p1: &p1, p2: &p2)
        // CommandInner: decode the literals.
        for _ in 0 ..< insert {
            if blockLengths[0] == 0 {
                // NextLiteralBlock: switch the literal block.
                try decodeBlockSwitch(&br, treeType: 0, blockTypeTrees: blockTypeTrees,
                                      blockLenTrees: blockLenTrees, blockLength: &blockLengths,
                                      blockTypeRB: &blockTypeRB)
            }
            // The literal context from the last two bytes and the mode.
            let blockType = blockTypeRB[0][1]
            let mode = ContextMode(rawValue: contextModes[blockType]) ?? .lsb6
            let context = brotliContext(p1: p1, p2: p2, mode: mode)
            let contextOffset = blockType << 6
            let treeIndex = Int(contextMap[contextOffset + context])
            let tree = literalGroup.htrees[treeIndex]
            let literal = try tree.decode(&br)
            p2 = p1
            p1 = UInt8(literal)
            ring.write(p1)
            // The decompression-bomb guard: check the limits before the
            // output grows (docs/decisions/0001-decoder-limits.md).
            try checkLimits(output.count)
            output.append(p1)
            blockLengths[0] -= 1
        }
        if remaining <= 0 { return }
        // CommandPostDecodeLiterals: the distance. The kCmdLut's distanceCode
        // is 0 for the implicit distance (reuse the last) and -1 for "read a
        // distance code from the stream" (the reference's distance_code >= 0
        // means implicit, < 0 means read).
        var distance: Int
        // The reference's s->distance_context as set during the distance
        // decode (ReadDistanceInternal sets 0; TakeDistanceFromRingBuffer
        // sets 1 >> code for codes 0..3). Used to compensate the double
        // distance-ring-buffer roll for dictionary references. Distinct
        // from the command's distanceContext (v.context), which selects the
        // distance Huffman tree.
        var dictRollContext: Int
        if distanceCode >= 0 {
            // The implicit distance: the reference's CommandPostDecodeLiterals
            // sets distance_context = distance_code ? 0 : 1 (the LUT's
            // distance_code is 0 for the implicit case, so context = 1),
            // decrements dist_rb_idx, and reads dist_rb[dist_rb_idx & 3].
            dictRollContext = 1
            distRing.idx -= 1
            distance = distRing.distances[distRing.idx & 3]
        } else {
            if blockLengths[2] == 0 {
                try decodeBlockSwitch(&br, treeType: 2, blockTypeTrees: blockTypeTrees,
                                      blockLenTrees: blockLenTrees, blockLength: &blockLengths,
                                      blockTypeRB: &blockTypeRB)
                distContextMapSliceOffset = blockTypeRB[2][1] << 2
            }
            // Read the distance code from the stream using the distance
            // Huffman tree selected by the context map (the reference's
            // ReadDistance). ReadDistanceInternal sets distance_context = 0;
            // TakeDistanceFromRingBuffer sets it to 1 >> code for codes 0..3
            // and rolls dist_rb_idx back by it (the "compensate double
            // distance-ring-buffer roll").
            let distTreeIndex = Int(distContextMap[distContextMapSliceOffset + distanceContext])
            let distTree = distanceGroup.htrees[distTreeIndex]
            let distCode = try distTree.decode(&br)
            // The reference's ReadDistanceInternal decrements the distance
            // block length after reading the code symbol, before converting
            // it. Without this the distance block switch never fires and
            // the distance context map slice goes stale.
            blockLengths[2] -= 1
            dictRollContext = 0
            if distCode <= 3 {
                dictRollContext = 1 >> distCode
                distance = distRing.distances[(distRing.idx + 3 - distCode) & 3]
                distRing.idx -= dictRollContext
            } else {
                distance = try decodeDistance(&br, code: distCode,
                                              decoder: distanceDecoder, ring: distRing)
            }
        }
        // The copy. The reference's max_distance is a high-water mark: it is
        // set to max_backward_distance whenever the ring buffer wraps
        // (COMMAND_POST_WRITE_1/2), and otherwise updated to
        // min(pos, max_backward_distance) before each copy — but NOT updated
        // when it already equals max_backward_distance. A distance larger
        // than max_distance is a dictionary reference. The dictionary path
        // uses the UNCLAMPED copy length (the reference's `i`); the LZ77
        // path is limited to the remaining length.
        if maxDistance != maxBackwardDistance {
            maxDistance = min(ring.pos, maxBackwardDistance)
        }
        let copy = min(copyLength, remaining)
        let roundTripsBefore = ring.roundTrips
        try copyFromDistance(distance, copyLength: copyLength,
                             lz77CopyLength: copy, ring: &ring,
                             output: &output, remaining: &remaining,
                             maxDistance: maxDistance, checkLimits: checkLimits)
        // The ring buffer wrap sets max_distance to max_backward_distance
        // (the reference's COMMAND_POST_WRITE_1/2).
        if ring.roundTrips > roundTripsBefore {
            maxDistance = maxBackwardDistance
        }
        // The distance ring buffer update (the reference's ProcessCommands):
        // the LZ77 path pushes the distance (dist_rb[idx & 3] = distance;
        // ++idx); the dictionary path does NOT push, it only compensates
        // the double roll (dist_rb_idx += distance_context).
        if distance > maxDistance {
            distRing.idx += dictRollContext
        } else {
            distRing.push(distance)
        }
    }

    /// Decode a distance code with the distance decoder (the reference's
    /// ReadDistance): short codes reference the ring buffer, direct and
    /// regular codes read extra bits.
    func decodeDistance<R: BrotliBitReader>(_ br: inout R, code: Int,
                        decoder: DistanceDecoder, ring: DistanceRingBuffer) throws -> Int {
        if code < 16 {
            return decoder.shortDistance(code, ring: ring)
        }
        let eb = decoder.extraBits[code]
        let extra = eb > 0 ? try br.readBits(eb) : 0
        let distance = decoder.offset[code] + (Int(extra) << decoder.npostfix)
        // The reference's FORMAT_DISTANCE check (decode.c:2183): a distance
        // above BROTLI_MAX_ALLOWED_DISTANCE is a format error.
        if distance > brotliMaxAllowedDistance {
            throw BrotliError(
                rule: "RFC 7932 §6.2",
                message: "distance \(distance) is past the maximum allowed distance \(brotliMaxAllowedDistance)")
        }
        return distance
    }

    /// Copy `copyLength` bytes from `distance` bytes back, handling the
    /// static dictionary (a distance larger than the max LZ77 distance).
    /// `copyLength` is the unclamped copy length (the reference's `i`, used
    /// for the dictionary lookup); `lz77CopyLength` is the clamped length for
    /// the LZ77 path.
    func copyFromDistance(_ distance: Int, copyLength: Int,
                          lz77CopyLength: Int, ring: inout RingBuffer,
                          output: inout [UInt8], remaining: inout Int,
                          maxDistance: Int, checkLimits: (Int) throws -> Void) throws {
        if distance > maxDistance {
            // A static dictionary reference. The reference uses the UNCLAMPED
            // copy length for the dictionary lookup (the transformed word can
            // be longer than the remaining length; the reference writes it
            // and lets the remaining length go negative, which is a later
            // error).
            guard let (word, transformIdx) = dictionaryWord(
                distance: distance, maxDistance: maxDistance,
                length: copyLength) else {
                throw BrotliError(
                    rule: "RFC 7932 Appendix A",
                    message: "invalid dictionary reference")
            }
            // The reference's FORMAT_TRANSFORM check (decode.c:2289): a
            // transform index past the table is a format error.
            if transformIdx >= brotliTransforms.numTransforms {
                throw BrotliError(
                    rule: "RFC 7932 Appendix B",
                    message: "transform index \(transformIdx) is past the table of \(brotliTransforms.numTransforms)")
            }
            let transformed = transformDictionaryWord(word, transformIdx: transformIdx)
            // The reference's FORMAT_TRANSFORM check (decode.c:2276): a
            // length-0 dictionary word after the transform is a format error.
            if transformed.isEmpty {
                throw BrotliError(
                    rule: "RFC 7932 Appendix B",
                    message: "invalid length-0 dictionary word after transform")
            }
            for byte in transformed {
                ring.write(byte)
                // The decompression-bomb guard: check the limits before the
                // output grows (docs/decisions/0001-decoder-limits.md).
                try checkLimits(output.count)
                output.append(byte)
                remaining -= 1
            }
            return
        }
        // An LZ77 copy. Copy byte by byte, appending each byte to the output
        // as it is written (the reference writes each byte to the ring buffer
        // and the output; a bulk copyBack then reading the last byte would
        // repeat the final byte for overlapping copies).
        for _ in 0 ..< lz77CopyLength {
            let byte = ring.read(back: distance)
            ring.write(byte)
            // The decompression-bomb guard: check the limits before the
            // output grows (docs/decisions/0001-decoder-limits.md).
            try checkLimits(output.count)
            output.append(byte)
            remaining -= 1
        }
    }

    /// Update the literal-context bytes p1 and p2 from the last two bytes written
    /// to the ring buffer (the reference reads the context from
    /// ringbuffer[pos-1] and ringbuffer[pos-2] at the start of every literal
    /// loop, decode.c:2109-2110, so they are current after every command, not
    /// just the literals).
    func updateContextBytes(_ ring: RingBuffer, p1: inout UInt8, p2: inout UInt8) {
        p1 = ring.buffer[(ring.pos - 1) & ring.mask]
        p2 = ring.buffer[(ring.pos - 2) & ring.mask]
    }

    /// Decode a block switch (the reference's DecodeBlockTypeAndLength).
    func decodeBlockSwitch<R: BrotliBitReader>(_ br: inout R, treeType: Int,
                           blockTypeTrees: [BrotliHuffmanTable?],
                           blockLenTrees: [BrotliHuffmanTable?],
                           blockLength: inout [Int],
                           blockTypeRB: inout [[Int]]) throws {
        let maxBlockType = numBlockTypes[treeType]
        guard maxBlockType > 1 else {
            throw BrotliError(
                rule: "RFC 7932 §6",
                message: "block switch with at most one block type")
        }
        guard let typeTree = blockTypeTrees[treeType],
              let lenTree = blockLenTrees[treeType] else {
            throw BrotliError(
                rule: "RFC 7932 §6",
                message: "block switch with no block-type tree")
        }
        var blockType = try typeTree.decode(&br)
        let lenSymbol = try lenTree.decode(&br)
        let nbits = brotliBlockLengthPrefixNbits[lenSymbol]
        let extra = try br.readBits(nbits)
        blockLength[treeType] = brotliBlockLengthPrefixOffsets[lenSymbol] + Int(extra)
        // Update the block-type ring buffer.
        if blockType == 1 {
            blockType = blockTypeRB[treeType][1] + 1
        } else if blockType == 0 {
            blockType = blockTypeRB[treeType][0]
        } else {
            blockType -= 2
        }
        if blockType >= maxBlockType {
            blockType -= maxBlockType
        }
        blockTypeRB[treeType][0] = blockTypeRB[treeType][1]
        blockTypeRB[treeType][1] = blockType
    }

    /// Read a command (the reference's ReadCommand).
    func readCommand<R: BrotliBitReader>(_ br: inout R, commandTree: BrotliHuffmanTable) throws -> (Int, Int, Int, Int) {
        let cmdCode = try commandTree.decode(&br)
        let v = brotliCmdLut[cmdCode]
        var insertLength = v.insertLenOffset
        if v.insertLenExtraBits > 0 {
            insertLength += Int(try br.readBits(v.insertLenExtraBits))
        }
        var copyLength = v.copyLenOffset
        if v.copyLenExtraBits > 0 {
            copyLength += Int(try br.readBits(v.copyLenExtraBits))
        }
        return (insertLength, copyLength, v.distanceCode, v.context)
    }
}

/// A Huffman tree group: the trees and their alphabet sizes.
public struct HuffmanTreeGroupData {
    /// The trees.
    public let htrees: [BrotliHuffmanTable]
    /// The maximum alphabet size.
    public let alphabetSizeMax: Int
    /// The alphabet size limit.
    public let alphabetSizeLimit: Int

    public init(htrees: [BrotliHuffmanTable], alphabetSizeMax: Int,
                alphabetSizeLimit: Int) {
        self.htrees = htrees
        self.alphabetSizeMax = alphabetSizeMax
        self.alphabetSizeLimit = alphabetSizeLimit
    }
}

/// The distance alphabet size (the reference's BROTLI_DISTANCE_ALPHABET_SIZE).
public func brotliDistanceAlphabetSize(
    npostfix: Int, ndirect: Int, maxDistanceBits: Int
) -> Int {
    16 + ndirect + (maxDistanceBits << (npostfix + 1))
}

/// The distance code limit (the reference's BrotliCalculateDistanceCodeLimit):
/// for a large-window stream, the distance alphabet is capped so that no code
/// maps to a distance above `maxDistance` (0x7FFFFFFC). Returns the largest
/// alphabet size whose codes stay within the limit.
///
/// The reference walks the interleaved group structure: strip the direct and
/// short codes, find the group that contains the first prohibited distance,
/// decrement to the last permitted group, and rebuild the alphabet size from
/// it.
public func brotliDistanceCodeLimit(
    maxDistance: Int, npostfix: Int, ndirect: Int
) -> Int {
    if maxDistance <= ndirect {
        return maxDistance + 16
    }
    // The first prohibited value; subtract the directly encoded region.
    let forbiddenDistance = maxDistance + 1
    var offset = forbiddenDistance - ndirect - 1
    // Remove the postfix and the head start.
    offset = (offset >> npostfix) + 4
    // The number of distance bits: a poor-man's log2floor.
    var tmp = offset / 2
    var ndistbits = 0
    while tmp != 0 {
        ndistbits += 1
        tmp >>= 1
    }
    // One bit is covered by the subrange addressing ("half").
    ndistbits -= 1
    // Find the subrange.
    let half = (offset >> ndistbits) & 1
    // The "group" part of the distance code.
    var group = ((ndistbits - 1) << 1) | half
    if group == 0 {
        return ndirect + 16
    }
    // Decrement the group so it is the last permitted group, then recalculate.
    group -= 1
    ndistbits = (group >> 1) + 1
    let postfix = (1 << npostfix) - 1
    // The alphabet size: the last permitted group plus the postfix.
    return ((group << npostfix) | postfix) + ndirect + 16 + 1
}

/// The literal context (the reference's BROTLI_CONTEXT): the context lookup
/// table maps the last byte and the second-to-last byte to a context ID.
public func brotliContext(p1: UInt8, p2: UInt8, mode: ContextMode) -> Int {
    let lut = BrotliContextLookupTable.table
    let base = mode.rawValue << 9
    return Int(lut[base + Int(p1)]) | Int(lut[base + 256 + Int(p2)])
}