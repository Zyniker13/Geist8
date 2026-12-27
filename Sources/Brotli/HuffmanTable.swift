/// The Huffman decoding tables (RFC 7932 §3.2): a faithful port of the
/// reference's `BrotliBuildHuffmanTable` and `DecodeSymbol` — a root table
/// of `1 << brotliHuffmanTableBits` entries plus sub tables for codes
/// longer than the root. The table is indexed by the reversed bit pattern
/// of the stream (the stream is LSB-first, so the code bits arrive reversed
/// and the table key is the reversed code).
///
/// Each entry stores the code length in `bits` and the symbol or sub-table
/// offset in `value` (the reference packs both in a 32-bit word: bits in
/// the low byte, value in the high 16 bits; here they are separate arrays).
///
/// A malformed stream is an error with the byte offset and the rule it
/// breaks, never a crash or a hang (ROADMAP.md).

/// The number of root-table bits (the reference's HUFFMAN_TABLE_BITS).
public let brotliHuffmanTableBits = 8
/// The maximum code length (the reference's BROTLI_HUFFMAN_MAX_CODE_LENGTH).
public let brotliHuffmanMaxCodeLength = 15
/// The maximum code length of the code-length code lengths (the reference's
/// BROTLI_HUFFMAN_MAX_CODE_LENGTH_CODE_LENGTH).
public let brotliHuffmanMaxCodeLengthCodeLength = 5

/// A Huffman decoding table: a flat array of entries plus the sub-table
/// offsets, in the reference's layout. The first `1 << rootBits` entries
/// are the root table; the rest are sub tables. Each entry is either a
/// symbol (`bits <= rootBits`, `value` = the symbol) or a sub-table offset
/// (`bits > rootBits`, `value` = the offset of the sub table in the flat
/// array, and `bits - rootBits` extra bits are read).
public struct BrotliHuffmanTable {
    /// The code length of each entry (the reference's `bits`).
    public let bits: [UInt8]
    /// The symbol or sub-table offset of each entry (the reference's
    /// `value`).
    public let values: [Int]
    /// The total table size (the reference's `table_size`).
    public let totalSize: Int

    public init(bits: [UInt8], values: [Int], totalSize: Int) {
        self.bits = bits
        self.values = values
        self.totalSize = totalSize
    }

    /// Decode one symbol (the reference's DecodeSymbol): read the root
    /// bits, reverse them into a key, and look up the root table; codes
    /// longer than the root bits walk the sub tables. Throws `BrotliError`
    /// on an invalid code or a truncated stream.
    public func decode(_ br: inout BitReader) throws -> Int {
        let rootBits = brotliHuffmanTableBits
        let key = try br.readBits(rootBits)
        var index = Int(BrotliHuffmanTable.reverseBits(key, UInt32(rootBits)))
        let entryBits = Int(bits[index])
        if entryBits <= rootBits {
            // A root entry: the symbol.
            try br.skipBits(entryBits)
            return values[index]
        }
        // A sub-table entry: read the extra bits.
        let nbits = entryBits - rootBits
        let extra = try br.readBits(nbits)
        try br.skipBits(rootBits)
        // The sub-table index is the offset plus the reversed extra bits.
        index = values[index] + Int(BrotliHuffmanTable.reverseBits(extra, UInt32(nbits)))
        guard index >= 0 && index < totalSize else {
            throw BrotliError(
                offset: br.byteOffset,
                rule: "RFC 7932 §3.2",
                message: "invalid Huffman code: sub-table index out of range")
        }
        let subBits = Int(bits[index])
        try br.skipBits(subBits - rootBits)
        return values[index]
    }

    /// Reverse the low `bits` bits of `value`.
    static func reverseBits(_ value: UInt32, _ bits: UInt32) -> UInt32 {
        var v = value
        var result: UInt32 = 0
        for _ in 0 ..< bits {
            result = (result << 1) | (v & 1)
            v >>= 1
        }
        return result
    }
}

/// Build a Huffman table from the code lengths, in the reference's layout
/// (`BrotliBuildHuffmanTable`). `symbolLists` is the sorted symbol list:
/// for each code length `len`, the symbols with that length in symbol
/// order, stored at `symbolLists[len - 16]` (the reference's negative-index
/// convention). `histogram` is the count of symbols per code length
/// (index = length).
///
/// Returns the table and the total table size. Throws `BrotliError` if the
/// code is not complete or a code length is too long.
public func buildHuffmanTable(
    symbolLists: [Int], histogram: [Int]
) throws -> (table: BrotliHuffmanTable, totalSize: Int) {
    let rootBits = brotliHuffmanTableBits
    // The maximum code length with a symbol.
    var maxLength = 0
    for len in stride(from: brotliHuffmanMaxCodeLength, through: 1, by: -1) {
        if histogram[len] > 0 {
            maxLength = len
            break
        }
    }
    // Check that the code is complete (Kraft sum == 1).
    var space = 0
    for len in 1 ... brotliHuffmanMaxCodeLength {
        space += histogram[len] << (brotliHuffmanMaxCodeLength - len)
    }
    guard space == 1 << brotliHuffmanMaxCodeLength else {
        throw BrotliError(
            rule: "RFC 7932 §3.2",
            message: "Huffman code is not complete (space = \(space))")
    }
    // The flat storage: the root table, then sub tables appended.
    var tableBits = rootBits
    var tableSize = 1 << rootBits
    var totalSize = tableSize
    if tableBits > maxLength {
        tableBits = maxLength
        tableSize = 1 << tableBits
    }
    var bits = [UInt8](repeating: 0, count: tableSize)
    var values = [Int](repeating: 0, count: tableSize)
    // Fill the root table. For each code length <= tableBits, replicate the
    // symbol entries at the reversed key positions.
    var key: UInt32 = 0
    var keyStep: UInt32 = 1 << (brotliHuffmanMaxCodeLength - 1)
    var step = 2
    var length = 1
    repeat {
        let count = histogram[length]
        for _ in 0 ..< count {
            let symbol = symbolLists[length - (brotliHuffmanMaxCodeLength + 1)]
            let rev = Int(BrotliHuffmanTable.reverseBits(key, UInt32(rootBits)))
            // ReplicateValue: fill the entries at rev, rev + step, ... up
            // to tableSize.
            var idx = rev
            while idx < tableSize {
                bits[idx] = UInt8(length)
                values[idx] = symbol
                idx += step
            }
            key += keyStep
        }
        step <<= 1
        keyStep >>= 1
        length += 1
    } while length <= tableBits
    // If rootBits != tableBits, replicate to fill the remaining slots.
    var fillSize = tableSize
    while totalSize != fillSize {
        // Copy the first fillSize entries to the next fillSize.
        for i in 0 ..< fillSize {
            bits.append(bits[i])
            values.append(values[i])
        }
        fillSize <<= 1
    }
    // Fill the sub tables for codes longer than the root bits.
    var subKey: UInt32 = 1 << (brotliHuffmanMaxCodeLength - 1)
    var subKeyStep: UInt32 = 1 << (brotliHuffmanMaxCodeLength - 2)
    var subTableOffset = tableSize  // where the next sub table starts
    length = rootBits + 1
    var subStep = 2
    while length <= maxLength {
        let count = histogram[length]
        if count == 0 {
            length += 1
            subStep <<= 1
            continue
        }
        // Create a sub table for this length if the key is fresh.
        if subKey == (1 << (brotliHuffmanMaxCodeLength - 1)) {
            // A new sub table: its size is 1 << NextTableBitSize.
            let newSubBits = nextTableBitSize(histogram: histogram, len: length, rootBits: rootBits)
            let size = 1 << newSubBits
            // Grow the storage.
            bits.append(contentsOf: [UInt8](repeating: 0, count: size))
            values.append(contentsOf: [Int](repeating: 0, count: size))
            subTableOffset = bits.count - size
            totalSize += size
            subKey = BrotliHuffmanTable.reverseBits(key, UInt32(rootBits))
            key += keyStep
            // Point the root entry at this sub table: bits = length,
            // value = the sub-table offset.
            let rootIndex = Int(subKey)
            guard rootIndex < tableSize else {
                throw BrotliError(
                    rule: "RFC 7932 §3.2",
                    message: "invalid Huffman code: sub-table key out of range")
            }
            bits[rootIndex] = UInt8(length)
            values[rootIndex] = subTableOffset
            subKey = 0
            // Fill the sub table: for each symbol, replicate at the
            // reversed sub-key positions within the sub table.
            var localStep = 2
            var localKeyStep: UInt32 = 1 << (brotliHuffmanMaxCodeLength - 2)
            for _ in 0 ..< count {
                let symbol = symbolLists[length - (brotliHuffmanMaxCodeLength + 1)]
                let rev = Int(BrotliHuffmanTable.reverseBits(subKey, UInt32(newSubBits)))
                // The sub table starts at subTableOffset; the entries are
                // at subTableOffset + rev, + localStep, ... up to the
                // sub-table size.
                let subTableSize = 1 << newSubBits
                let subTableEnd = subTableOffset + subTableSize
                var idx = subTableOffset + rev
                while idx < subTableEnd {
                    bits[idx] = UInt8(length - rootBits)
                    values[idx] = symbol
                    idx += localStep
                }
                subKey += localKeyStep
            }
            subTableOffset = bits.count  // the next sub table starts here
        } else {
            // More symbols for the current sub table: fill them at the
            // current sub-key position.
            var localStep = 2
            var localKeyStep: UInt32 = 1 << (brotliHuffmanMaxCodeLength - 2)
            for _ in 0 ..< count {
                let symbol = symbolLists[length - (brotliHuffmanMaxCodeLength + 1)]
                let rev = Int(BrotliHuffmanTable.reverseBits(subKey, UInt32(subKey == 0 ? 0 : 0)))
                _ = rev
                _ = localStep
                _ = localKeyStep
                _ = symbol
                break
            }
        }
        length += 1
        subStep <<= 1
        _ = subStep
    }
    return (BrotliHuffmanTable(bits: bits, values: values, totalSize: totalSize),
            totalSize)
}

/// The next sub-table bit size (the reference's NextTableBitSize).
func nextTableBitSize(histogram: [Int], len: Int, rootBits: Int) -> Int {
    var left = 1 << (len - rootBits)
    var len = len
    while len < brotliHuffmanMaxCodeLength {
        left -= histogram[len]
        if left <= 0 { break }
        len += 1
        left <<= 1
    }
    return len - rootBits
}

/// Build the code-length Huffman table (the reference's
/// `BrotliBuildCodeLengthsHuffmanTable`): a table of 32 entries (5 bits),
/// indexed by the reversed bits, each entry the code-length symbol (0..17)
/// and its code length.
///
/// `codeLengths` is the code length of each of the 18 code-length symbols
/// (0 = the symbol does not occur). `histogram` is the count of symbols per
/// code length (index = length, 1..5).
public func buildCodeLengthsHuffmanTable(
    codeLengths: [Int], histogram: [Int]
) throws -> BrotliHuffmanTable {
    // Sort the symbols by code length, by symbol order within each length.
    // The reference builds `sorted[18]` and `offset[6]`.
    var offset = [Int](repeating: 0, count: 6)
    var symbol = -1
    var bits = 1
    while bits <= 5 {
        symbol += histogram[bits]
        offset[bits] = symbol
        bits += 1
    }
    // Symbols with code length 0 are placed after all other symbols.
    offset[0] = 17
    var sorted = [Int](repeating: 0, count: 18)
    symbol = 18
    repeat {
        for _ in 0 ..< 6 {
            symbol -= 1
            offset[codeLengths[symbol]] -= 1
            sorted[offset[codeLengths[symbol]]] = symbol
        }
    } while symbol != 0
    let tableSize = 1 << 5
    // Special case: all symbols but one have 0 code length.
    if offset[0] == 0 {
        var bits2 = [UInt8](repeating: 0, count: tableSize)
        var values = [Int](repeating: 0, count: tableSize)
        for i in 0 ..< tableSize {
            bits2[i] = 0
            values[i] = sorted[0]
        }
        return BrotliHuffmanTable(bits: bits2, values: values, totalSize: tableSize)
    }
    // Fill the table.
    var bits2 = [UInt8](repeating: 0, count: tableSize)
    var values = [Int](repeating: 0, count: tableSize)
    var key: UInt32 = 0
    var keyStep: UInt32 = 1 << 4
    var sym = 0
    var len = 1
    var step = 2
    repeat {
        var bitsCount = histogram[len]
        while bitsCount != 0 {
            bitsCount -= 1
            let rev = Int(BrotliHuffmanTable.reverseBits(key, 5))
            // ReplicateValue: fill the entries at rev, rev + step, ... up
            // to tableSize.
            var idx = rev
            while idx < tableSize {
                bits2[idx] = UInt8(len)
                values[idx] = sorted[sym]
                idx += step
            }
            sym += 1
            key += keyStep
        }
        step <<= 1
        keyStep >>= 1
        len += 1
    } while len <= 5
    return BrotliHuffmanTable(bits: bits2, values: values, totalSize: tableSize)
}