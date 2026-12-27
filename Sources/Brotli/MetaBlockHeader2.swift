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
    var space = 32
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
            space -= 32 >> value
            numCodes += 1
            codeLengthHisto[value] += 1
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
    // in symbol order, stored at symbolLists[len - 16].
    var symbolLists = [Int](repeating: 0, count: 16)
    var nextSymbol = [Int](repeating: 0, count: 16)
    for (symbol, len) in codeLengths.enumerated() where len > 0 {
        symbolLists[len - 16 + nextSymbol[len]] = symbol
        nextSymbol[len] += 1
    }
    return try buildHuffmanTable(symbolLists: symbolLists, histogram: histogram)
}

/// Build a simple Huffman table from a simple prefix code (the reference's
/// `BrotliBuildSimpleHuffmanTable`).
func buildSimpleHuffmanTable(
    _ code: SimplePrefixCode, alphabetSizeMax: Int
) throws -> BrotliHuffmanTable {
    // The simple code has 1..4 symbols with code lengths 1..3. Build a
    // 256-entry root table (the reference uses HUFFMAN_TABLE_BITS = 8).
    let rootBits = 8
    let rootSize = 1 << rootBits
    var bits = [UInt8](repeating: 0, count: rootSize)
    var values = [Int](repeating: 0, count: rootSize)
    // The number of symbols and their code lengths.
    let symbols = code.symbols
    let lengths = code.codeLengths
    // For a simple code, the codes are assigned in order: symbol 0 gets code
    // 0, symbol 1 gets code 1, etc. (for 2 symbols), or the tree-select
    // pattern (for 4 symbols). The reference's BrotliBuildSimpleHuffmanTable
    // handles the cases; for simplicity, build the table by assigning each
    // symbol its code and replicating.
    // The codes: for NSYM symbols with the standard lengths, the codes are
    // the canonical codes. For NSYM=1: code 0 (1 bit). NSYM=2: codes 0, 1
    // (1 bit each). NSYM=3: codes 0, 2, 3 (1, 2, 2 bits). NSYM=4: the
    // tree-select pattern.
    // Assign codes to symbols.
    var symbolToCode = [Int](repeating: 0, count: symbols.count)
    switch symbols.count {
    case 1:
        symbolToCode[0] = 0
    case 2:
        symbolToCode[0] = 0
        symbolToCode[1] = 1
    case 3:
        symbolToCode[0] = 0
        symbolToCode[1] = 2
        symbolToCode[2] = 3
    default:
        // 4 symbols: the tree-select pattern. The code lengths are
        // [2,2,2,2] or [1,2,3,3]; the codes are assigned canonically.
        if lengths == [1, 2, 3, 3] {
            symbolToCode = [0, 2, 4, 6]
        } else {
            symbolToCode = [0, 1, 2, 3]
        }
    }
    // Fill the table: for each symbol, replicate its code at the reversed
    // key positions.
    for (i, symbol) in symbols.enumerated() {
        let len = lengths[i]
        let code = symbolToCode[i]
        let rev = Int(BrotliHuffmanTable.reverseBits(UInt32(code), UInt32(len)))
        var idx = rev
        let step = 1 << (rootBits - len)
        while idx < rootSize {
            bits[idx] = UInt8(len)
            values[idx] = symbol
            idx += step
        }
    }
    return BrotliHuffmanTable(bits: bits, values: values, totalSize: rootSize)
}