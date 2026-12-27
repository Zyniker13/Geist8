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
    /// The number of root-table bits this table uses. The regular Huffman
    /// tables use 8 (HUFFMAN_TABLE_BITS); the code-length table uses 5
    /// (BROTLI_HUFFMAN_MAX_CODE_LENGTH_CODE_LENGTH).
    public let rootBits: Int

    public init(bits: [UInt8], values: [Int], totalSize: Int,
                rootBits: Int = brotliHuffmanTableBits) {
        self.bits = bits
        self.values = values
        self.totalSize = totalSize
        self.rootBits = rootBits
    }

    /// Decode one symbol (the reference's DecodeSymbol): peek the root
    /// bits, look up the root table directly (the table was built with
    /// reversed keys, so the stream's low bits are the table index), then
    /// consume only the code's bit length; codes longer than the root bits
    /// walk the sub tables. Throws `BrotliError` on an invalid code or a
    /// truncated stream.
    public func decode<R: BrotliBitReader>(_ br: inout R) throws -> Int {
        let rootBits = self.rootBits
        // Peek the root bits without consuming them. The reference reads a fixed
        // 16-bit window unmasked, so near the end of the stream the peek is
        // zero-filled beyond the input rather than an error.
        let key = try br.peekBitsPadded(rootBits)
        var index = Int(key)
        let entryBits = Int(bits[index])
        if entryBits <= rootBits {
            // A root entry: the symbol. Consume the code's bit length. The
            // reference drops only the code's bit length, which may be fewer
            // than the bits available near the end of the stream.
            try br.skipBits(min(entryBits, br.remainingBits))
            return values[index]
        }
        // A sub-table entry: the code is longer than the root bits.
        // The reference (DecodeSymbol): drop the root bits (HUFFMAN_TABLE_BITS),
        // use the next `nbits` bits (WITHOUT consuming them yet) as the
        // sub-table index adjustment, then drop the sub-table entry's bits
        // (BROTLI_HC_FAST_LOAD_BITS = len - root_bits). So: peek the root
        // bits, drop them, peek the nbits index bits, then drop subBits.
        try br.skipBits(rootBits)
        let nbits = entryBits - rootBits
        let extra = try br.peekBits(nbits)
        // The sub-table index: the reference adds value + extra to the root
        // index (the value is the sub-table offset relative to the root entry).
        let rootIndex = index
        index = rootIndex + values[rootIndex] + Int(extra)
        guard index >= 0 && index < totalSize else {
            throw BrotliError(
                offset: br.byteOffset,
                rule: "RFC 7932 §3.2",
                message: "invalid Huffman code: sub-table index out of range")
        }
        let subBits = Int(bits[index])
        // Drop the sub-table entry's bits (BROTLI_HC_FAST_LOAD_BITS =
        // len - root_bits for the sub-table entry).
        try br.skipBits(subBits)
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
/// order, stored as `symbolLists[len][i]`. `histogram` is the count of
/// symbols per code length (index = length).
///
/// Returns the table and the total table size. Throws `BrotliError` if the
/// code is not complete or a code length is too long.
public func buildHuffmanTable(
    symbolLists: [[Int]], histogram: [Int]
) throws -> (table: BrotliHuffmanTable, totalSize: Int) {
    let rootBits = brotliHuffmanTableBits
    // Mutable copies: the sub-table fill consumes symbolLists and grows the
    // table storage in place.
    var symbolLists = symbolLists
    var histogram = histogram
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
    // symbol entries at the reversed key positions. The reference's key_step
    // is BROTLI_REVERSE_BITS_LOWEST = 1 << 7 = 128 (the reversed-bit domain:
    // the canonical code's bits are in the high bits of the key, and the table
    // index is the reversed low 8 bits).
    var key: UInt32 = 0
    var keyStep: UInt32 = 1 << 7
    var step = 2
    var length = 1
    repeat {
        let count = histogram[length]
        for i in 0 ..< count {
            let symbol = symbolLists[length][i]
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
    // Fill the sub tables for codes longer than the root bits (the
    // reference's 2nd-level table fill, huffman.c BrotliBuildHuffmanTable).
    // The reference's constants: key_step = BROTLI_REVERSE_BITS_LOWEST >>
    // (root_bits - 1) = 128 >> 7 = 1; sub_key starts at BROTLI_REVERSE_BITS_LOWEST
    // << 1 = 256 (the "fresh" marker); sub_key_step = BROTLI_REVERSE_BITS_LOWEST
    // = 128; step = 2. The root table's reversed key is carried in `key` across
    // the sub-table fills (it is NOT reset), and each sub-table entry is
    // replicated from sub_key with step (ReplicateValue walks `end` down by
    // step, so the filled indices are rev, rev - step, ... down to > 0).
    var keyStepSub: UInt32 = 1  // BROTLI_REVERSE_BITS_LOWEST >> (root_bits - 1)
    var subKey: UInt32 = 1 << 8  // 256, the fresh marker
    var subKeyStep: UInt32 = 1 << 7  // 128
    var subStep = 2
    var subTableOffset = tableSize  // where the next sub table starts
    var subTableSize = 1  // the current sub table's size
    length = rootBits + 1
    while length <= maxLength {
        // Fill the sub table: for each symbol, create a sub table if the key
        // is fresh, then replicate at the reversed sub-key positions. The
        // reference checks the fresh marker INSIDE the symbol loop (`for (;
        // count[len] != 0; --count[len]) { if (sub_key == fresh) {...} ... }`),
        // so a new sub table is created every time the key wraps.
        while histogram[length] != 0 {
            // Create a sub table for this length if the key is fresh.
            if subKey == (1 << 8) {
                // A new sub table: its size is 1 << NextTableBitSize.
                let newSubBits = nextTableBitSize(histogram: histogram, len: length, rootBits: rootBits)
                let size = 1 << newSubBits
                // Grow the storage.
                bits.append(contentsOf: [UInt8](repeating: 0, count: size))
                values.append(contentsOf: [Int](repeating: 0, count: size))
                subTableOffset = bits.count - size
                subTableSize = size
                totalSize += size
                subKey = BrotliHuffmanTable.reverseBits(key, UInt32(rootBits))
                key += keyStepSub
                // Point the root entry at this sub table: bits = table_bits +
                // root_bits, value = the sub-table offset relative to the root
                // entry (the reference stores table - root_table - sub_key, and
                // the decode adds value + extra to the root index).
                let rootIndex = Int(subKey)
                guard rootIndex < tableSize else {
                    throw BrotliError(
                        rule: "RFC 7932 §3.2",
                        message: "invalid Huffman code: sub-table key out of range")
                }
                bits[rootIndex] = UInt8(newSubBits + rootBits)
                values[rootIndex] = subTableOffset - rootIndex
                subKey = 0
            }
            histogram[length] -= 1
            let symbol = symbolLists[length][0]
            symbolLists[length].removeFirst()
            let rev = Int(BrotliHuffmanTable.reverseBits(subKey, UInt32(rootBits)))
            // ReplicateValue(&table[rev], step, table_size, code): the
            // reference walks `end` from table_size down by step, writing at
            // table[rev + end] until end <= 0 — the indices base + rev + k
            // * step for 0 <= rev + k*step < size.
            var end = subTableSize
            repeat {
                end -= subStep
                let idx = subTableOffset + rev + end
                bits[idx] = UInt8(length - rootBits)
                values[idx] = symbol
            } while end > 0
            subKey += subKeyStep
        }
        subStep <<= 1
        subKeyStep >>= 1
        length += 1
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
            let len = codeLengths[symbol]
            // The reference places at sorted[offset[len]] then decrements
            // offset[len] (post-decrement); the index is the value BEFORE
            // the decrement.
            sorted[offset[len]] = symbol
            offset[len] -= 1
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
        return BrotliHuffmanTable(bits: bits2, values: values, totalSize: tableSize,
                                  rootBits: 5)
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
    return BrotliHuffmanTable(bits: bits2, values: values, totalSize: tableSize,
                              rootBits: 5)
}