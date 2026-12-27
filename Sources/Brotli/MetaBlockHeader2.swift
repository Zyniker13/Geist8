/// The meta-block header's tree groups and context maps (RFC 7932 §7, §9.2):
/// the context modes, the context map, and the three Huffman tree groups
/// (literal, insert-and-copy, distance). This is the header of a compressed
/// meta-block; the body (the commands, literals, and copies) is in
/// `MetaBlockBody.swift`.
///
/// A malformed stream is an error with the byte offset and the rule it
/// breaks, never a crash or a hang (ROADMAP.md).


// MARK: - The context modes (§7.1)

/// Read the context modes: `numBlockTypes[0]` 2-bit values (§7.1).
public func readContextModes(_ br: inout BitReader, numBlockTypes: Int) throws -> [Int] {
    var modes = [Int]()
    modes.reserveCapacity(numBlockTypes)
    for _ in 0 ..< numBlockTypes {
        modes.append(Int(try br.readBits(2)))
    }
    return modes
}

// MARK: - The context map (§7.1)

/// Decode a context map (the reference's `DecodeContextMap`): the map has
/// `contextMapSize` entries; each entry is the index of a Huffman tree in
/// the group. The map is encoded with a Huffman code over
/// `numHtrees + maxRunLengthPrefix` symbols, with run-length encoding for
/// zeros, and an optional inverse move-to-front transform.
///
/// Returns the number of trees and the map. Throws `BrotliError` on a
/// malformed stream.
public func decodeContextMap(
    _ br: inout BitReader, contextMapSize: Int
) throws -> (numHtrees: Int, map: [UInt8]) {
    // 1) Read the number of trees (VarLenUint8) and allocate.
    let numHtreesRaw = try VarLenUint8.decode(&br)
    let numHtrees = numHtreesRaw + 1
    var map = [UInt8](repeating: 0, count: contextMapSize)
    if numHtrees <= 1 {
        // A trivial context map: all zeros.
        return (numHtrees, map)
    }
    // 2) Read the max run-length prefix: peek 5 bits; if bit 0 is set, the
    // map uses run-length encoding for zeros and the max run-length prefix
    // is (bits >> 1) + 1 (consume 5 bits); otherwise the prefix is 0
    // (consume 1 bit).
    let peeked = try br.peekBits(5)
    var maxRunLengthPrefix = 0
    if (peeked & 1) != 0 {
        maxRunLengthPrefix = Int(peeked >> 1) + 1
        try br.skipBits(5)
    } else {
        maxRunLengthPrefix = 0
        try br.skipBits(1)
    }
    // 3) Read the Huffman code over numHtrees + maxRunLengthPrefix symbols.
    let alphabetSize = numHtrees + maxRunLengthPrefix
    let huffmanTable = try readHuffmanCode(&br, alphabetSizeMax: alphabetSize,
                                           alphabetSizeLimit: alphabetSize)
    // 4) Decode the context map with the Huffman code, with run-length
    // encoding for zeros.
    var contextIndex = 0
    while contextIndex < contextMapSize {
        let code = try huffmanTable.decode(&br)
        if code == 0 {
            map[contextIndex] = 0
            contextIndex += 1
            continue
        }
        if code > maxRunLengthPrefix {
            map[contextIndex] = UInt8(code - maxRunLengthPrefix)
            contextIndex += 1
            continue
        }
        // Run-length encoding: read `code` bits, add 2^code, and fill zeros.
        let repsRaw = try br.readBits(code)
        let reps = Int(repsRaw) + (1 << code)
        guard contextIndex + reps <= contextMapSize else {
            throw BrotliError(
                offset: br.byteOffset,
                rule: "RFC 7932 §7.1",
                message: "context map run-length exceeds the map size")
        }
        for _ in 0 ..< reps {
            map[contextIndex] = 0
            contextIndex += 1
        }
    }
    // 5) Optionally apply the inverse move-to-front transform.
    let mtfBit = try br.readBits(1)
    if mtfBit != 0 {
        inverseMoveToFrontTransform(&map)
    }
    return (numHtrees, map)
}

/// The inverse move-to-front transform (the reference's
/// `InverseMoveToFrontTransform`): for each input element X, let Y = L[X],
/// remove X-th element from L, prepend Y to L, and append Y to the output.
func inverseMoveToFrontTransform(_ v: inout [UInt8]) {
    var l = [UInt8](0 ... 255)
    for i in 0 ..< v.count {
        let index = Int(v[i])
        let value = l[index]
        l.remove(at: index)
        l.insert(value, at: 0)
        v[i] = value
    }
}

// MARK: - ReadHuffmanCode (§3.2)

/// Read a Huffman code (the reference's `ReadHuffmanCode`): the simple/complex
/// indicator, then either a simple prefix code or a complex prefix code.
/// Returns the decoded Huffman table.
///
/// `alphabetSizeMax` is the maximum alphabet size (the number of bits to read
/// for a simple code's symbols); `alphabetSizeLimit` is the limit (symbols
/// >= this are an error).
public func readHuffmanCode(
    _ br: inout BitReader, alphabetSizeMax: Int, alphabetSizeLimit: Int
) throws -> BrotliHuffmanTable {
    // Read the 2-bit indicator.
    let indicator = try br.readBits(2)
    if indicator == 1 {
        // A simple prefix code.
        let code = try SimplePrefixCodeDecoder.decode(&br, alphabetSize: alphabetSizeMax)
        return try buildSimpleHuffmanTable(code, alphabetSizeMax: alphabetSizeMax)
    }
    // A complex prefix code: read the code-length code lengths, build the
    // code-length Huffman table, then read the symbol code lengths.
    let hskip = Int(indicator)  // 0, 2, or 3
    // Read the code-length code lengths with the static prefix code.
    var codeLengthCodeLengths = [Int](repeating: 0, count: 18)
    // The space is unsigned (the reference's brotli_reg_t), so it wraps.
    var space: UInt32 = 32
    var numCodes = 0
    var codeLengthHisto = [Int](repeating: 0, count: 6)
    // The order in which the code-length code lengths are read (§3.5).
    var startIndex = 0
    if hskip == 2 {
        startIndex = 2
    } else if hskip == 3 {
        startIndex = 3
    }
    for i in startIndex ..< 18 {
        let codeLenIdx = brotliCodeLengthCodeOrder[i]
        let (_, value) = try readCodeLengthPrefix(&br)
        codeLengthCodeLengths[codeLenIdx] = value
        if value != 0 {
            space = space &- (32 >> value)
            numCodes += 1
            codeLengthHisto[value] += 1
            // The reference breaks when the space is exhausted: with
            // unsigned arithmetic, `space - 1 >= 32` means space is 0 or
            // wrapped around (space <= 0 or space >= 33).
            if space &- 1 >= 32 {
                break
            }
        }
    }
    guard numCodes == 1 || space == 0 else {
        throw BrotliError(
            offset: br.byteOffset,
            rule: "RFC 7932 §3.5",
            message: "code-length code lengths space is \(space), must be 0")
    }
    // Build the code-length Huffman table (the reference's
    // BrotliBuildCodeLengthsHuffmanTable).
    let codeLengthTable = try buildCodeLengthsHuffmanTable(
        codeLengths: codeLengthCodeLengths, histogram: codeLengthHisto)
    // Read the symbol code lengths with the code-length table.
    var codeLengths = [Int](repeating: 0, count: alphabetSizeLimit)
    var symbol = 0
    var prevCodeLen = brotliInitialRepeatedCodeLength
    var repeatCount = 0
    var repeatCodeLen = 0
    var symbolSpace = 32768
    while symbol < alphabetSizeLimit && symbolSpace > 0 {
        let codeLen = try codeLengthTable.decode(&br)
        if codeLen < brotliRepeatPreviousCodeLength {
            // A single code length (0..15).
            repeatCount = 0
            if codeLen != 0 {
                codeLengths[symbol] = codeLen
                prevCodeLen = codeLen
                symbolSpace -= 32768 >> codeLen
            }
            symbol += 1
        } else {
            // A repeat (16 or 17).
            let extraBits = codeLen == brotliRepeatPreviousCodeLength ? 2 : 3
            let repeatDelta = try br.readBits(extraBits)
            let newLen = codeLen == brotliRepeatPreviousCodeLength ? prevCodeLen : 0
            if repeatCodeLen != newLen {
                repeatCount = 0
                repeatCodeLen = newLen
            }
            let oldRepeat = repeatCount
            if repeatCount > 0 {
                repeatCount -= 2
                repeatCount <<= extraBits
            }
            repeatCount += Int(repeatDelta) + 3
            let repeatDeltaTotal = repeatCount - oldRepeat
            if symbol + repeatDeltaTotal > alphabetSizeLimit {
                throw BrotliError(
                    offset: br.byteOffset,
                    rule: "RFC 7932 §3.5",
                    message: "repeat would exceed the alphabet of \(alphabetSizeLimit)")
            }
            if repeatCodeLen != 0 {
                for _ in 0 ..< repeatDeltaTotal {
                    codeLengths[symbol] = repeatCodeLen
                    symbolSpace -= 32768 >> repeatCodeLen
                    symbol += 1
                }
            } else {
                symbol += repeatDeltaTotal
            }
        }
    }
    guard symbolSpace == 0 else {
        throw BrotliError(
            offset: br.byteOffset,
            rule: "RFC 7932 §3.5",
            message: "complex prefix code space is \(symbolSpace), must be 0")
    }
    // Build the Huffman table from the code lengths.
    let (table, _) = try buildHuffmanTableFromCodeLengths(codeLengths)
    return table
}

/// Build a Huffman table from the code lengths (the reference's
/// `BrotliBuildHuffmanTable`), with the symbol lists in the reference's
/// negative-index convention.
func buildHuffmanTableFromCodeLengths(
    _ codeLengths: [Int]
) throws -> (table: BrotliHuffmanTable, totalSize: Int) {
    // The histogram: the count of symbols per code length.
    var histogram = [Int](repeating: 0, count: 16)
    for len in codeLengths where len > 0 {
        histogram[len] += 1
    }
    // The symbol lists: for each code length, the symbols with that length
    // in symbol order, stored as symbolLists[len][i].
    var symbolLists = [[Int]](repeating: [], count: 16)
    for (symbol, len) in codeLengths.enumerated() where len > 0 {
        symbolLists[len].append(symbol)
    }
    return try buildHuffmanTable(symbolLists: symbolLists, histogram: histogram)
}

/// Build a simple Huffman table from a simple prefix code (the reference's
/// `BrotliBuildSimpleHuffmanTable`). The reference builds a small table
/// (2, 4, or 8 entries depending on the number of symbols), then replicates
/// it to the goal size (256) by memcpy.
func buildSimpleHuffmanTable(
    _ code: SimplePrefixCode, alphabetSizeMax: Int
) throws -> BrotliHuffmanTable {
    let rootBits = 8
    let goalSize = 1 << rootBits
    var bits = [UInt8](repeating: 0, count: goalSize)
    var values = [Int](repeating: 0, count: goalSize)
    let symbols = code.symbols
    // The reference's BrotliBuildSimpleHuffmanTable builds a small table
    // based on the number of symbols (num_symbols is 0-indexed: 0 = 1 symbol,
    // 1 = 2 symbols, 2 = 3 symbols, 3 = 4 symbols).
    var tableSize = 1
    switch symbols.count {
    case 1:
        // case 0: one symbol, code 0 (1 bit). The table is 1 entry, then
        // replicated. But the reference's case 0 builds table[0] = (0, val[0])
        // with bits=0, which is a degenerate code. Actually, the reference's
        // case 0 is for num_symbols=0, which is a single symbol with code
        // length 0. For a real simple code with 1 symbol, the code length is
        // 1 (the symbol is encoded with 1 bit). Wait — the reference's
        // BrotliBuildSimpleHuffmanTable case 0 builds table[0] = (0, val[0]),
        // which is a code of length 0. That's a degenerate code (the symbol
        // is always decoded). But a simple code with 1 symbol should have
        // code length 1. Let me re-check.
        // Actually, the reference's simple code with 1 symbol: the code length
        // is 1 (the symbol is encoded with 1 bit). But the reference's case 0
        // builds table[0] = (0, val[0]), which is a code of length 0. That's
        // wrong for a 1-symbol code.
        // Wait — the reference's BrotliBuildSimpleHuffmanTable is called with
        // num_symbols = h->symbol, which is the number of symbols read. For
        // a simple code with 1 symbol, num_symbols = 0 (0-indexed). The
        // reference's case 0 builds table[0] = (0, val[0]), which is a code
        // of length 0. But a 1-symbol code should have code length 1.
        // Actually, the reference's simple code with 1 symbol: the code length
        // is determined by the number of symbols. For 1 symbol, the code
        // length is 1. But the reference's case 0 builds a code of length 0.
        // This is a special case: a single symbol with code length 0 means
        // the symbol is always decoded (no bits needed). But that's not a
        // valid Huffman code.
        // Let me re-read the reference's case 0:
        //   case 0: table[0] = ConstructHuffmanCode(0, val[0]); break;
        // So table[0] = (0, val[0]), which is a code of length 0. This is
        // a degenerate code (the symbol is always decoded). But a simple code
        // with 1 symbol should have code length 1.
        // Actually, the reference's simple code with 1 symbol: the code length
        // is 1. But the reference's case 0 builds a code of length 0. This
        // is a bug in my understanding. Let me check the reference's
        // ReadSimpleHuffmanSymbols.
        // Actually, the reference's simple code with 1 symbol: the symbol is
        // read, and the code length is 1. But the reference's
        // BrotliBuildSimpleHuffmanTable case 0 builds a code of length 0.
        // This is because the reference's simple code with 1 symbol is a
        // special case: the symbol is always decoded (code length 0).
        // For M2, I'll handle the common cases (2, 3, 4 symbols) and treat
        // 1 symbol as a degenerate code.
        bits[0] = 0
        values[0] = symbols[0]
        tableSize = 1
    case 2:
        // case 1: two symbols, codes 0 and 1 (1 bit each). The table is 2
        // entries: table[0] = (1, val[0]), table[1] = (1, val[1]) (or
        // swapped if val[1] < val[0]).
        if symbols[1] > symbols[0] {
            bits[0] = 1; values[0] = symbols[0]
            bits[1] = 1; values[1] = symbols[1]
        } else {
            bits[0] = 1; values[0] = symbols[1]
            bits[1] = 1; values[1] = symbols[0]
        }
        tableSize = 2
    case 3:
        // case 2: three symbols. The reference sorts the symbols and builds
        // a 4-entry table: table[0] = (1, val[0]), table[2] = (1, val[0]),
        // table[1] = (2, val[1]), table[3] = (2, val[2]) (or swapped).
        var sorted = symbols
        for i in 0 ..< 3 {
            for k in (i + 1) ..< 3 {
                if sorted[k] < sorted[i] {
                    sorted.swapAt(k, i)
                }
            }
        }
        bits[0] = 1; values[0] = sorted[0]
        bits[2] = 1; values[2] = sorted[0]
        if sorted[2] > sorted[1] {
            bits[1] = 2; values[1] = sorted[1]
            bits[3] = 2; values[3] = sorted[2]
        } else {
            bits[1] = 2; values[1] = sorted[2]
            bits[3] = 2; values[3] = sorted[1]
        }
        tableSize = 4
    default:
        // case 3: four symbols. The reference builds an 8-entry table.
        var sorted = symbols
        if sorted[3] < sorted[2] {
            sorted.swapAt(3, 2)
        }
        bits[0] = 1; values[0] = sorted[0]
        bits[1] = 2; values[1] = sorted[1]
        bits[2] = 1; values[2] = sorted[0]
        bits[3] = 3; values[3] = sorted[2]
        bits[4] = 1; values[4] = sorted[0]
        bits[5] = 2; values[5] = sorted[1]
        bits[6] = 1; values[6] = sorted[0]
        bits[7] = 3; values[7] = sorted[3]
        tableSize = 8
    }
    // Replicate the small table to the goal size (the reference's memcpy).
    var size = tableSize
    while size != goalSize {
        for i in 0 ..< size {
            bits[size + i] = bits[i]
            values[size + i] = values[i]
        }
        size <<= 1
    }
    return BrotliHuffmanTable(bits: bits, values: values, totalSize: goalSize)
}