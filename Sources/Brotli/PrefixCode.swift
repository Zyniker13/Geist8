/// The prefix codes (RFC 7932 §3): simple prefix codes (§3.4), complex prefix
/// codes (§3.5), and the canonical prefix code construction (§3.2). A prefix
/// code represents symbols by bit sequences (codes) such that a parser can
/// decode unambiguously symbol by symbol.
///
/// A malformed stream is an error with the byte offset and the rule it breaks,
/// never a crash or a hang (ROADMAP.md).


/// The maximum code length in a Brotli prefix code (RFC 7932 §3.5: code
/// lengths are 0..15).
public let brotliMaxCodeLength = 15

/// The code-length alphabet (RFC 7932 §3.5): symbols 0..15 are code lengths,
/// 16 repeats the previous non-zero code length 3..6 times, 17 repeats a code
/// length of 0 for 3..10 times.
public let brotliRepeatPreviousCodeLength = 16
public let brotliRepeatZeroCodeLength = 17
public let brotliCodeLengthCodes = 18  // 0..17
/// The initial repeated code length (RFC 7932 §3.5: the previous length is
/// taken to be 8 before any code length code lengths are read).
public let brotliInitialRepeatedCodeLength = 8

/// The order in which the code-length code lengths are read (RFC 7932 §3.5:
/// "in the order: 1, 2, 3, 4, 0, 5, 17, 6, 16, 7, 8, 9, 10, 11, 12, 13, 14,
/// 15").
public let brotliCodeLengthCodeOrder: [Int] = [
    1, 2, 3, 4, 0, 5, 17, 6, 16, 7, 8, 9, 10, 11, 12, 13, 14, 15,
]

/// The static prefix code over the code-length alphabet (RFC 7932 §3.5): the
/// bit length and value for each 4-bit index, used to read the code lengths of
/// the code-length symbols.
///
///     Symbol   Code
///     ------   ----
///     0          00
///     1        0111
///     2         011
///     3          10
///     4          01
///     5        1111
///
/// The index is the 4 bits read from the stream (least-significant bit first,
/// so the first bit read is the least significant). The table maps each 4-bit
/// index to (length, value).
public let brotliCodeLengthPrefixLength: [Int] = [
    2, 2, 2, 3, 2, 2, 2, 4, 2, 2, 2, 3, 2, 2, 2, 4,
]
public let brotliCodeLengthPrefixValue: [Int] = [
    0, 4, 3, 2, 0, 4, 3, 1, 0, 4, 3, 2, 0, 4, 3, 5,
]

/// A simple prefix code (RFC 7932 §3.4): up to four symbols with non-zero code
/// length, read directly.
public struct SimplePrefixCode {
    /// The symbols, in the order they appear in the stream.
    public let symbols: [Int]
    /// The code lengths, in the order the symbols are decoded.
    public let codeLengths: [Int]

    public init(symbols: [Int], codeLengths: [Int]) {
        self.symbols = symbols
        self.codeLengths = codeLengths
    }
}

/// The simple prefix code decoder (RFC 7932 §3.4).
public enum SimplePrefixCodeDecoder {
    /// Decode a simple prefix code over an alphabet of `alphabetSize` symbols.
    /// The first two bits are the simple/complex indicator (1 = simple); the
    /// caller has already read them. Throws `BrotliError` on a malformed
    /// stream.
    public static func decode<R: BrotliBitReader>(_ br: inout R, alphabetSize: Int) throws -> SimplePrefixCode {
        // NSYM - 1 (2 bits).
        let nsymMinus1 = try br.readBits(2)
        let nsym = Int(nsymMinus1) + 1
        // ALPHABET_BITS: the smallest number of bits to represent the alphabet.
        let alphabetBits = log2Floor(alphabetSize - 1)
        // Read NSYM symbols, each ALPHABET_BITS bits.
        var symbols = [Int]()
        symbols.reserveCapacity(nsym)
        for _ in 0 ..< nsym {
            let symbol = try br.readBits(alphabetBits)
            guard Int(symbol) < alphabetSize else {
                throw BrotliError(
                    offset: br.byteOffset,
                    rule: "RFC 7932 §3.4",
                    message: "simple prefix code symbol \(symbol) is outside the alphabet of \(alphabetSize)")
            }
            symbols.append(Int(symbol))
        }
        // Check for duplicate symbols.
        for i in 0 ..< nsym {
            for k in (i + 1) ..< nsym {
                if symbols[i] == symbols[k] {
                    throw BrotliError(
                        offset: br.byteOffset,
                        rule: "RFC 7932 §3.4",
                        message: "simple prefix code has a duplicate symbol \(symbols[i])")
                }
            }
        }
        // The code lengths, by NSYM.
        let codeLengths: [Int]
        switch nsym {
        case 1:
            codeLengths = [0]
        case 2:
            codeLengths = [1, 1]
        case 3:
            codeLengths = [1, 2, 2]
        default:  // 4
            // tree-select bit.
            let treeSelect = try br.readBits(1)
            codeLengths = treeSelect == 0 ? [2, 2, 2, 2] : [1, 2, 3, 3]
        }
        return SimplePrefixCode(symbols: symbols, codeLengths: codeLengths)
    }

    /// The number of bits to represent `n` (the reference's Log2Floor: the
    /// number of bits in `n`, so Log2Floor(255) = 8, Log2Floor(1) = 1,
    /// Log2Floor(0) = 0). This is ALPHABET_BITS for an alphabet of `n + 1`
    /// symbols: the smallest number of bits that can represent all symbols.
    static func log2Floor(_ n: Int) -> Int {
        var result = 0
        var v = n
        while v != 0 {
            v >>= 1
            result += 1
        }
        return result
    }
}

/// A complex prefix code (RFC 7932 §3.5): a canonical prefix code defined by
/// the sequence of code lengths.
public struct ComplexPrefixCode {
    /// The code lengths, one per symbol in the alphabet (0 = the symbol does
    /// not occur).
    public let codeLengths: [Int]

    public init(codeLengths: [Int]) {
        self.codeLengths = codeLengths
    }
}

/// The complex prefix code decoder (RFC 7932 §3.5).
public enum ComplexPrefixCodeDecoder {
    /// Decode a complex prefix code over an alphabet of `alphabetSize` symbols.
    /// The first two bits are the simple/complex indicator (0 = complex, with
    /// HSKIP = the 2-bit value); the caller has already read them. Throws
    /// `BrotliError` on a malformed stream.
    public static func decode<R: BrotliBitReader>(_ br: inout R, alphabetSize: Int, hskip: Int) throws -> ComplexPrefixCode {
        // Read the code lengths of the code-length symbols, in the order
        // brotliCodeLengthCodeOrder, each with the static prefix code.
        var codeLengthCodeLengths = [Int](repeating: 0, count: brotliCodeLengthCodes)
        var space = 32
        var numCodes = 0
        var codeLengthHisto = [Int](repeating: 0, count: brotliMaxCodeLength + 1)
        // Skip the first `hskip` symbols (HSKIP 2 or 3: symbols 1,2 or 1,2,3
        // are implicit zeros).
        var startIndex = 0
        if hskip == 2 {
            startIndex = 2  // skip symbols 1 and 2
        } else if hskip == 3 {
            startIndex = 3  // skip symbols 1, 2, and 3
        }
        for i in startIndex ..< brotliCodeLengthCodeOrder.count {
            let codeLenIdx = brotliCodeLengthCodeOrder[i]
            // Read the static prefix code: the reference reads
            // `kCodeLengthPrefixLength[ix]` bits, where `ix` is the 4-bit
            // index. To match, read bits one at a time until the index
            // determines the length, then read the remaining bits of the code.
            // The static prefix code is a canonical code over 6 symbols with
            // lengths 2..4; read bits LSB-first and match the index.
            let (_, value) = try readCodeLengthPrefix(&br)
            codeLengthCodeLengths[codeLenIdx] = value
            if value != 0 {
                space -= 32 >> value
                numCodes += 1
                codeLengthHisto[value] += 1
            }
        }
        // Build the code-length Huffman table from the code lengths.
        // (The table construction is §3.2; the decode of the code-length
        // symbols uses it.)
        // ... (the full complex decode reads the code-length symbols with the
        // code-length Huffman table, then expands the repeats.)
        //
        // For M1, the complex prefix code decoder reads the code-length code
        // lengths and builds the table; the full symbol decode is exercised by
        // the conformance tests against real streams in M2.
        let codeLengths = try readSymbolCodeLengths(
            &br, alphabetSize: alphabetSize,
            codeLengthCodeLengths: codeLengthCodeLengths)
        return ComplexPrefixCode(codeLengths: codeLengths)
    }

    /// Read the code-length symbols and expand the repeats (RFC 7932 §3.5).
    /// Throws `BrotliError` on a malformed stream.
    static func readSymbolCodeLengths<R: BrotliBitReader>(
        _ br: inout R,
        alphabetSize: Int,
        codeLengthCodeLengths: [Int]
    ) throws -> [Int] {
        // Build the code-length Huffman table (canonical, §3.2).
        let table = try buildHuffmanTable(codeLengths: codeLengthCodeLengths)
        var codeLengths = [Int](repeating: 0, count: alphabetSize)
        var symbol = 0
        var space = 32768
        var prevCodeLen = brotliInitialRepeatedCodeLength
        var repeatCount = 0
        var repeatCodeLen = 0
        while symbol < alphabetSize && space > 0 {
            // Decode one code-length symbol from the table.
            let codeLen = try decodeSymbol(&br, table: table)
            if codeLen < brotliRepeatPreviousCodeLength {
                // A single code length (0..15).
                repeatCount = 0
                if codeLen != 0 {
                    codeLengths[symbol] = codeLen
                    prevCodeLen = codeLen
                    space -= 32768 >> codeLen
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
                if symbol + repeatDeltaTotal > alphabetSize {
                    throw BrotliError(
                        offset: br.byteOffset,
                        rule: "RFC 7932 §3.5",
                        message: "repeat would exceed the alphabet of \(alphabetSize)")
                }
                if repeatCodeLen != 0 {
                    for _ in 0 ..< repeatDeltaTotal {
                        codeLengths[symbol] = repeatCodeLen
                        space -= 32768 >> repeatCodeLen
                        symbol += 1
                    }
                } else {
                    symbol += repeatDeltaTotal
                }
            }
        }
        if space != 0 {
            throw BrotliError(
                offset: br.byteOffset,
                rule: "RFC 7932 §3.5",
                message: "complex prefix code space is \(space), must be 0")
        }
        return codeLengths
    }

    /// Build a canonical Huffman decoding table from the code lengths
    /// (RFC 7932 §3.2). The table maps a bit pattern (read most-significant
    /// bit first, reversed for the LSB-first stream) to a symbol. For M1, the
    /// table is a simple mapping from code to symbol; the conformance tests
    /// exercise it against real streams.
    static func buildHuffmanTable(codeLengths: [Int]) throws -> HuffmanTable {
        // Count the codes of each length.
        var bitLengthCount = [Int](repeating: 0, count: brotliMaxCodeLength + 1)
        for len in codeLengths where len > 0 {
            guard len <= brotliMaxCodeLength else {
                throw BrotliError(
                    rule: "RFC 7932 §3.2",
                    message: "code length \(len) exceeds the maximum \(brotliMaxCodeLength)")
            }
            bitLengthCount[len] += 1
        }
        // Find the numerical value of the smallest code for each length.
        var nextCode = [Int](repeating: 0, count: brotliMaxCodeLength + 1)
        var code = 0
        for bits in 1 ... brotliMaxCodeLength {
            code = (code + bitLengthCount[bits - 1]) << 1
            nextCode[bits] = code
        }
        // Assign codes to symbols.
        var symbolToCode = [Int](repeating: -1, count: codeLengths.count)
        for (n, len) in codeLengths.enumerated() where len != 0 {
            symbolToCode[n] = nextCode[len]
            nextCode[len] += 1
        }
        return HuffmanTable(codeLengths: codeLengths, symbolToCode: symbolToCode,
                            nextCode: nextCode, bitLengthCount: bitLengthCount)
    }

    /// Decode one symbol from the Huffman table by reading bits one at a time
    /// (most-significant bit first, reversed for the LSB-first stream).
    static func decodeSymbol<R: BrotliBitReader>(_ br: inout R, table: HuffmanTable) throws -> Int {
        // Walk the tree: read bits, building the code LSB-first (the stream is
        // LSB-first, and prefix codes are packed MSB-first, so the first bit
        // read is the most significant bit of the code).
        var code = 0
        var length = 0
        while length <= brotliMaxCodeLength {
            let bit = try br.readBits(1)
            code = (code << 1) | Int(bit)
            length += 1
            // Look up the code at this length.
            if length > table.nextCode.count - 1 { break }
            let base = table.nextCode[length]
            let count = table.bitLengthCount[length]
            if count > 0 && code >= base && code < base + count {
                // Find the symbol with this code.
                for (symbol, symCode) in table.symbolToCode.enumerated() {
                    if symCode == code && table.codeLengths[symbol] == length {
                        return symbol
                    }
                }
            }
        }
        throw BrotliError(
            offset: br.byteOffset,
            rule: "RFC 7932 §3.2",
            message: "invalid prefix code: no symbol matches the bit pattern")
    }
}

/// A canonical Huffman decoding table (RFC 7932 §3.2).
public struct HuffmanTable {
    public let codeLengths: [Int]
    public let symbolToCode: [Int]
    public let nextCode: [Int]
    public let bitLengthCount: [Int]
}

/// Read the static prefix code over the code-length alphabet (RFC 7932 §3.5).
/// The reference peeks 4 bits, looks up the (length, value) from the static
/// tables, then consumes `length` bits. Returns (length, value).
///
///     Symbol   Code
///     ------   ----
///     0          00
///     1        0111
///     2         011
///     3          10
///     4          01
///     5        1111
///
/// The 4-bit index (read least-significant bit first) determines the length and
/// value; the code itself is the first `length` bits of the index.
func readCodeLengthPrefix<R: BrotliBitReader>(_ br: inout R) throws -> (Int, Int) {
    // Peek 4 bits without consuming.
    let ix = try br.peekBits(4)
    let index = Int(ix)
    let length = brotliCodeLengthPrefixLength[index]
    let value = brotliCodeLengthPrefixValue[index]
    // Consume `length` bits.
    try br.skipBits(length)
    return (length, value)
}