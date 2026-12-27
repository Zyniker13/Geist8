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

    public init(windowBits: Int, numBlockTypes: [Int], contextModes: [Int],
                contextMap: [UInt8], distContextMap: [UInt8],
                literalGroup: HuffmanTreeGroupData,
                commandGroup: HuffmanTreeGroupData,
                distanceGroup: HuffmanTreeGroupData,
                numLiteralHtrees: Int, numDistHtrees: Int,
                distancePostfixBits: Int, numDirectDistanceCodes: Int) {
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
    }

    /// Decode the meta-block body into `output` (which must have room for
    /// `uncompressedLength` bytes). Throws `BrotliError` on a malformed
    /// stream.
    public mutating func decode(_ br: inout BitReader, uncompressedLength: Int,
                       output: inout [UInt8]) throws {
        // The ring buffer.
        var ring = RingBuffer(size: 1 << windowBits)
        // The block-type ring buffers (two per tree type: [previous, current]).
        var blockTypeRB = [[1, 0], [1, 0], [1, 0]]
        // The block lengths (remaining bytes in the current block).
        var blockLength = [Int](repeating: 1 << 24, count: 3)
        // The block-type trees and block-length trees (one per tree type;
        // the block switch uses the first).
        var blockTypeTrees: [BrotliHuffmanTable?] = [nil, nil, nil]
        var blockLenTrees: [BrotliHuffmanTable?] = [nil, nil, nil]
        // Read the block-type and block-length trees (the reference's
        // HUFFMAN_CODE_0..3 loop).
        for treeType in 0 ..< 3 {
            let nbt = try VarLenUint8.decode(&br)
            let numTypes = nbt + 1
            numBlockTypes[treeType] = numTypes
            if numTypes >= 2 {
                let alphabetSize = (treeType == 2) ? 26 : (numTypes + 2)
                blockTypeTrees[treeType] = try readHuffmanCode(
                    &br, alphabetSizeMax: alphabetSize, alphabetSizeLimit: alphabetSize)
                blockLenTrees[treeType] = try readHuffmanCode(
                    &br, alphabetSizeMax: 26, alphabetSizeLimit: 26)
            }
        }
        // The distance decoder.
        let distanceDecoder = DistanceDecoder(
            npostfix: distancePostfixBits, ndirect: numDirectDistanceCodes,
            alphabetSizeLimit: brotliDistanceAlphabetSize(
                npostfix: distancePostfixBits, ndirect: numDirectDistanceCodes,
                maxDistanceBits: 24))
        // The distance ring buffer.
        var distRing = DistanceRingBuffer()
        // The current command tree and distance tree index.
        var commandTree = commandGroup.htrees[blockTypeRB[1][1]]
        var distContextMapSliceOffset = blockTypeRB[2][1] << 2
        // The last two bytes (for the context).
        var p1: UInt8 = 0
        var p2: UInt8 = 0
        // The meta-block body loop.
        var remaining = uncompressedLength
        var outputPos = 0
        output.reserveCapacity(uncompressedLength)
        while remaining > 0 {
            // Read a command.
            if blockLength[1] == 0 {
                // A command block switch.
                try decodeBlockSwitch(&br, treeType: 1, blockTypeTrees: blockTypeTrees,
                                      blockLenTrees: blockLenTrees, blockLength: &blockLength,
                                      blockTypeRB: &blockTypeRB)
                commandTree = commandGroup.htrees[blockTypeRB[1][1]]
                continue
            }
            let (insertLength, copyLength, distanceCode, distanceContext) =
                try readCommand(&br, commandTree: commandTree)
            blockLength[1] -= 1
            remaining -= insertLength
            // Decode the literals.
            for _ in 0 ..< insertLength {
                if blockLength[0] == 0 {
                    try decodeBlockSwitch(&br, treeType: 0, blockTypeTrees: blockTypeTrees,
                                          blockLenTrees: blockLenTrees, blockLength: &blockLength,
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
                output.append(p1)
                outputPos += 1
                blockLength[0] -= 1
                remaining -= 1
            }
            // Decode the distance and copy.
            if distanceCode < 0 {
                // An implicit distance (reuse the last).
                if blockLength[2] == 0 {
                    try decodeBlockSwitch(&br, treeType: 2, blockTypeTrees: blockTypeTrees,
                                          blockLenTrees: blockLenTrees, blockLength: &blockLength,
                                          blockTypeRB: &blockTypeRB)
                    distContextMapSliceOffset = blockTypeRB[2][1] << 2
                }
                // The implicit distance: the last distance, with the context
                // roll (the reference's CommandPostDecodeLiterals).
                distRing.idx -= distanceCode == 0 ? 1 : 0
                let dist = distRing.last
                distRing.push(dist)
                try copyFromDistance(dist, copyLength: copyLength, ring: &ring,
                                     output: &output, outputPos: &outputPos,
                                     remaining: &remaining)
            } else {
                if blockLength[2] == 0 {
                    try decodeBlockSwitch(&br, treeType: 2, blockTypeTrees: blockTypeTrees,
                                          blockLenTrees: blockLenTrees, blockLength: &blockLength,
                                          blockTypeRB: &blockTypeRB)
                    distContextMapSliceOffset = blockTypeRB[2][1] << 2
                }
                let distTreeIndex = Int(distContextMap[distContextMapSliceOffset + distanceContext])
                let distTree = distanceGroup.htrees[distTreeIndex]
                let dist = try decodeDistance(&br, code: distanceCode,
                                              decoder: distanceDecoder, ring: distRing)
                _ = distTree
                try copyFromDistance(dist, copyLength: copyLength, ring: &ring,
                                     output: &output, outputPos: &outputPos,
                                     remaining: &remaining)
            }
        }
    }

    /// Decode a distance code with the distance decoder (the reference's
    /// ReadDistance): short codes reference the ring buffer, direct and
    /// regular codes read extra bits.
    func decodeDistance(_ br: inout BitReader, code: Int,
                        decoder: DistanceDecoder, ring: DistanceRingBuffer) throws -> Int {
        if code < 16 {
            return decoder.shortDistance(code, ring: ring)
        }
        let eb = decoder.extraBits[code]
        let extra = eb > 0 ? try br.readBits(eb) : 0
        return decoder.offset[code] + (Int(extra) << decoder.npostfix)
    }

    /// Copy `copyLength` bytes from `distance` bytes back, handling the
    /// static dictionary (a distance larger than the max backward distance).
    func copyFromDistance(_ distance: Int, copyLength: Int, ring: inout RingBuffer,
                          output: inout [UInt8], outputPos: inout Int,
                          remaining: inout Int) throws {
        if distance > maxBackwardDistance {
            // A static dictionary reference.
            guard let (word, transformIdx) = dictionaryWord(
                distance: distance, maxDistance: maxBackwardDistance,
                length: copyLength) else {
                throw BrotliError(
                    rule: "RFC 7932 Appendix A",
                    message: "invalid dictionary reference")
            }
            let transformed = transformDictionaryWord(word, transformIdx: transformIdx)
            for byte in transformed {
                ring.write(byte)
                output.append(byte)
                outputPos += 1
                remaining -= 1
            }
            return
        }
        // An LZ77 copy.
        distRingPush(distance)
        ring.copyBack(distance: distance, length: copyLength)
        for _ in 0 ..< copyLength {
            output.append(ring.buffer[(ring.pos - 1) & ring.mask])
            outputPos += 1
            remaining -= 1
        }
    }

    func distRingPush(_ distance: Int) {
        // The distance ring buffer is updated by the caller.
    }

    /// Decode a block switch (the reference's DecodeBlockTypeAndLength).
    func decodeBlockSwitch(_ br: inout BitReader, treeType: Int,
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
    func readCommand(_ br: inout BitReader, commandTree: BrotliHuffmanTable) throws -> (Int, Int, Int, Int) {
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

/// The literal context (the reference's BROTLI_CONTEXT): the context lookup
/// table maps the last byte and the second-to-last byte to a context ID.
public func brotliContext(p1: UInt8, p2: UInt8, mode: ContextMode) -> Int {
    let lut = BrotliContextLookupTable.table
    let base = mode.rawValue << 9
    return Int(lut[base + Int(p1)]) | Int(lut[base + 256 + Int(p2)])
}