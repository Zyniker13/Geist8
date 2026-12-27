/// The one-shot decoder: decode a whole Brotli stream (RFC 7932 §9.1, §9.2)
/// in one call. This is the M2 "Done when" entry point: every corpus and
/// fixture file decodes one-shot to its original.
///
/// A malformed stream is an error with the byte offset and the rule it
/// breaks, never a crash or a hang (ROADMAP.md).


// MARK: - The one-shot decoder

/// The limit-check closure for a decode: the options' ratio cap and the
/// library's absolute output cap (docs/decisions/0001-decoder-limits.md).
/// The one-shot decoder and the streaming driver share this builder so their
/// limits match exactly.
func makeCheckLimits(inputBytes: Int, options: BrotliDecodeOptions) -> (Int) throws -> Void {
    { outputBytes in
        try brotliCheckOutputLimit(outputBytes: outputBytes, inputBytes: inputBytes,
                                   maxCompressionRatio: options.maxCompressionRatio)
    }
}

/// Decode a Brotli stream from `input` and return the uncompressed bytes.
/// Throws `BrotliError` on a malformed stream.
public func brotliDecode(_ input: [UInt8]) throws -> [UInt8] {
    try brotliDecode(input, options: BrotliDecodeOptions())
}

/// Decode a Brotli stream from `input` with the given limits and return the
/// uncompressed bytes. Throws `BrotliError` on a malformed stream or when a
/// limit is exceeded.
///
/// - Parameters:
///   - input: the compressed stream.
///   - options: the decode options (the limits); the default is the library's
///     documented limits (docs/decisions/0001-decoder-limits.md).
public func brotliDecode(_ input: [UInt8], options: BrotliDecodeOptions) throws -> [UInt8] {
    var br = BitReader(input)
    // The total compressed input length, for the compression-ratio limit
    // (docs/decisions/0001-decoder-limits.md).
    let inputBytes = input.count
    // The limit check closure: the options' ratio cap and the library's
    // absolute output cap (docs/decisions/0001-decoder-limits.md).
    let checkLimits = makeCheckLimits(inputBytes: inputBytes, options: options)
    // The stream header (§9.1): the window bits and the large-window flag.
    let streamHeader = try WBITSCode.decodeResult(&br)
    let windowBits = streamHeader.windowBits
    var output = [UInt8]()
    // The ring buffer persists across meta-blocks (the reference's s->pos and
    // ringbuffer are decoder state, reset only at BrotliDecoderStateInit). The
    // meta-block body's max_distance and dictionary-vs-LZ77 decision depend on
    // the ring position carried over from previous meta-blocks. The distance
    // ring buffer (dist_rb) also persists (the reference initializes it only at
    // init), so short-distance codes in a later meta-block see the distances
    // pushed by earlier ones.
    var ring = RingBuffer(size: 1 << windowBits)
    var distRing = DistanceRingBuffer()
    // The max_distance high-water mark also persists (the reference's
    // s->max_distance is decoder state): it is set to max_backward_distance
    // whenever the ring buffer wraps and is the threshold for the
    // dictionary-vs-LZ77 decision.
    var maxDistance = 0
    // The meta-block loop (§9.2).
    var isLast = false
    while !isLast {
        // The meta-block header.
        let header = try MetaBlockHeaderDecoder.decode(&br)
        isLast = header.isLast
        switch header.kind {
        case .empty:
            continue
        case .metadata:
            // Skip the metadata bytes (byte-aligned).
            try br.alignToByteBoundary()
            let metadata = try br.readBytes(header.metadataLength)
            _ = metadata
            try br.alignToByteBoundary()
            continue
        case .uncompressed:
            // Copy the uncompressed bytes (byte-aligned).
            try br.alignToByteBoundary()
            let bytes = try br.readBytes(header.uncompressedLength)
            // The decompression-bomb guard: check the limits before the output
            // grows (docs/decisions/0001-decoder-limits.md).
            try checkLimits(output.count + bytes.count)
            output.append(contentsOf: bytes)
            for byte in bytes {
                ring.write(byte)
            }
            continue
        case .compressed:
            // Decode the compressed meta-block. The reference does NOT align
            // to a byte boundary after a compressed meta-block: the next
            // meta-block header (or the stream end) starts immediately. The
            // alignment only happens at the stream end (and for uncompressed
            // / metadata meta-blocks).
            try decodeCompressedMetaBlock(
                &br, windowBits: windowBits, largeWindow: streamHeader.largeWindow,
                ring: &ring, distRing: &distRing,
                maxDistance: &maxDistance,
                uncompressedLength: header.uncompressedLength, output: &output,
                checkLimits: checkLimits)
            continue
        }
    }
    // The stream ends at a byte boundary (the reference's
    // BrotliJumpToByteBoundary at METABLOCK_DONE for the last meta-block).
    try br.alignToByteBoundary()
    return output
}

/// Read a compressed meta-block's prelude: the block-type and block-length
/// trees, the tree groups, and the context maps — everything but the body
/// loop. Returns the body decoder the caller runs (the one-shot decoder runs
/// it immediately; the streaming driver runs it resumable across chunks).
///
/// The prelude is a pure read (no output, no ring-buffer writes), so the
/// streaming driver can restart it from a mark when a need-more pause
/// interrupts it: the same bits produce the same decoder.
func readCompressedMetaBlockPrelude(
    _ br: inout some BrotliBitReader, windowBits: Int, largeWindow: Bool
) throws -> MetaBlockBodyDecoder {
    // The block-type and block-length trees (the reference's HUFFMAN_CODE_0..3
    // loop): for each of the 3 tree types, read the number of block types,
    // then (if >= 2) the block-type tree, the block-length tree, and the
    // first block length.
    var numBlockTypes = [Int](repeating: 1, count: 3)
    var blockTypeTrees: [BrotliHuffmanTable?] = [nil, nil, nil]
    var blockLenTrees: [BrotliHuffmanTable?] = [nil, nil, nil]
    // The block lengths start at the block size cap (the reference's
    // BrotliDecoderStateMetablockBegin); the HUFFMAN_CODE_3 loop reads the
    // first block length only when the tree type has >= 2 block types.
    var blockLengths = [Int](repeating: 1 << 24, count: 3)
    for treeType in 0 ..< 3 {
        let nbt = try VarLenUint8.decode(&br)
        numBlockTypes[treeType] = nbt + 1
        if nbt + 1 >= 2 {
            // The type tree's alphabet is num_block_types + 2 for EVERY tree
            // type (the reference's HUFFMAN_CODE_1); the 26 is the LEN tree's
            // alphabet (BROTLI_NUM_BLOCK_LEN_SYMBOLS), read below.
            let alphabetSize = nbt + 1 + 2
            blockTypeTrees[treeType] = try readHuffmanCode(
                &br, alphabetSizeMax: alphabetSize, alphabetSizeLimit: alphabetSize)
            blockLenTrees[treeType] = try readHuffmanCode(
                &br, alphabetSizeMax: 26, alphabetSizeLimit: 26)
            // The first block length (the reference's SafeReadBlockLength).
            guard let lenTree = blockLenTrees[treeType] else { continue }
            let lenSymbol = try lenTree.decode(&br)
            let nbits = brotliBlockLengthPrefixNbits[lenSymbol]
            let extra = try br.readBits(nbits)
            blockLengths[treeType] = brotliBlockLengthPrefixOffsets[lenSymbol] + Int(extra)
        }
    }
    // The distance postfix bits and the number of direct distance codes
    // (6 bits: 2 for NPOSTFIX, 4 for the NDIRECT prefix).
    let distBits = try br.readBits(6)
    let distancePostfixBits = Int(distBits & 3)
    let numDirectDistanceCodes = Int(distBits >> 2) << distancePostfixBits
    // The context modes (one per literal block type).
    let contextModes = try readContextModes(&br, numBlockTypes: numBlockTypes[0])
    // The literal context map.
    let literalMap = try decodeContextMap(&br, contextMapSize: numBlockTypes[0] << 6)
    // The distance context map.
    let distMap = try decodeContextMap(&br, contextMapSize: numBlockTypes[2] << 2)
    // The three tree groups.
    let literalGroup = try decodeTreeGroup(
        &br, numHtrees: literalMap.numHtrees,
        alphabetSizeMax: brotliNumLiteralSymbols,
        alphabetSizeLimit: brotliNumLiteralSymbols)
    let commandGroup = try decodeTreeGroup(
        &br, numHtrees: numBlockTypes[1],
        alphabetSizeMax: brotliNumCommandSymbols,
        alphabetSizeLimit: brotliNumCommandSymbols)
    let distanceAlphabetSizeMax = brotliDistanceAlphabetSize(
        npostfix: distancePostfixBits, ndirect: numDirectDistanceCodes,
        maxDistanceBits: 24)
    // For a large-window stream the distance alphabet is capped by the code
    // limit (the reference's CONTEXT_MAP_2: BrotliCalculateDistanceCodeLimit);
    // otherwise the limit equals the max.
    let distanceAlphabetSizeLimit = largeWindow
        ? brotliDistanceCodeLimit(
            maxDistance: 0x7FFFFFFC, npostfix: distancePostfixBits,
            ndirect: numDirectDistanceCodes)
        : distanceAlphabetSizeMax
    let distanceGroup = try decodeTreeGroup(
        &br, numHtrees: distMap.numHtrees,
        alphabetSizeMax: distanceAlphabetSizeMax,
        alphabetSizeLimit: distanceAlphabetSizeLimit)
    // Build the body decoder; the caller runs the body.
    return MetaBlockBodyDecoder(
        windowBits: windowBits,
        numBlockTypes: numBlockTypes,
        contextModes: contextModes,
        contextMap: literalMap.map,
        distContextMap: distMap.map,
        literalGroup: literalGroup,
        commandGroup: commandGroup,
        distanceGroup: distanceGroup,
        numLiteralHtrees: literalMap.numHtrees,
        numDistHtrees: distMap.numHtrees,
        distancePostfixBits: distancePostfixBits,
        numDirectDistanceCodes: numDirectDistanceCodes,
        blockTypeTrees: blockTypeTrees,
        blockLenTrees: blockLenTrees,
        blockLengths: blockLengths)
}

/// Decode a compressed meta-block: read the prelude (the trees, the tree
/// groups, the context maps), then run the meta-block body. The ring buffer
/// persists across meta-blocks (the reference's s->pos and ringbuffer are
/// decoder state), so it is passed in and mutated.
///
/// The limit-check closure is built by `makeCheckLimits`; the streaming
/// driver (M3) reuses the same builder so its limits match the one-shot
/// decoder's exactly.
func decodeCompressedMetaBlock(
    _ br: inout some BrotliBitReader, windowBits: Int, largeWindow: Bool,
    ring: inout RingBuffer,
    distRing: inout DistanceRingBuffer, maxDistance: inout Int,
    uncompressedLength: Int, output: inout [UInt8],
    checkLimits: (Int) throws -> Void
) throws {
    var body = try readCompressedMetaBlockPrelude(
        &br, windowBits: windowBits, largeWindow: largeWindow)
    try body.decode(&br, ring: &ring, distRing: &distRing, maxDistance: &maxDistance,
                    uncompressedLength: uncompressedLength, output: &output,
                    checkLimits: checkLimits)
}

/// Decode a Huffman tree group (the reference's HuffmanTreeGroupDecode):
/// `numHtrees` Huffman codes.
func decodeTreeGroup(
    _ br: inout some BrotliBitReader, numHtrees: Int,
    alphabetSizeMax: Int, alphabetSizeLimit: Int
) throws -> HuffmanTreeGroupData {
    var htrees = [BrotliHuffmanTable]()
    htrees.reserveCapacity(numHtrees)
    for i in 0 ..< numHtrees {
        let table = try readHuffmanCode(
            &br, alphabetSizeMax: alphabetSizeMax,
            alphabetSizeLimit: alphabetSizeLimit)
        htrees.append(table)
    }
    return HuffmanTreeGroupData(
        htrees: htrees, alphabetSizeMax: alphabetSizeMax,
        alphabetSizeLimit: alphabetSizeLimit)
}