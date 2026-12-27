import XCTest

@testable import Brotli

/// M1 §3: the prefix codes. Simple prefix codes (§3.4), the canonical prefix
/// code construction (§3.2), and the static prefix code over the code-length
/// alphabet (§3.5).
final class PrefixCodeTests: XCTestCase {
    /// The simple prefix code with NSYM = 2: both symbols have code length 1.
    func testSection34_simpleTwoSymbols() throws {
        // The 2-bit simple/complex indicator (1 = simple), then NSYM - 1 = 1
        // (2 bits), then 2 symbols, each ALPHABET_BITS. For an alphabet of 256
        // (literals), ALPHABET_BITS = 8. Symbols: 65 and 66.
        var bits: [Bool] = []
        func append(_ n: Int, _ count: Int) {
            for i in 0 ..< count {
                bits.append((n >> i) & 1 == 1)
            }
        }
        append(1, 2)  // indicator: 1 = simple (LSB first: 1, 0)
        append(1, 2)  // NSYM - 1 = 1
        append(65, 8)  // symbol 65
        append(66, 8)  // symbol 66
        let bytes = packBits(bits)
        var br = BitReader(bytes)
        _ = try br.readBits(2)  // indicator
        let code = try SimplePrefixCodeDecoder.decode(&br, alphabetSize: 256)
        XCTAssertEqual(code.symbols, [65, 66])
        XCTAssertEqual(code.codeLengths, [1, 1])
    }

    /// The simple prefix code with NSYM = 4 and tree-select 0: lengths 2,2,2,2.
    func testSection34_simpleFourSymbolsTreeSelect0() throws {
        var bits: [Bool] = []
        func append(_ n: Int, _ count: Int) {
            for i in 0 ..< count {
                bits.append((n >> i) & 1 == 1)
            }
        }
        append(1, 2)  // indicator: 1 = simple
        append(3, 2)  // NSYM - 1 = 3
        append(1, 8); append(2, 8); append(3, 8); append(4, 8)  // symbols
        append(0, 1)  // tree-select = 0
        let bytes = packBits(bits)
        var br = BitReader(bytes)
        _ = try br.readBits(2)  // indicator
        let code = try SimplePrefixCodeDecoder.decode(&br, alphabetSize: 256)
        XCTAssertEqual(code.symbols, [1, 2, 3, 4])
        XCTAssertEqual(code.codeLengths, [2, 2, 2, 2])
    }

    /// The simple prefix code with NSYM = 4 and tree-select 1: lengths 1,2,3,3.
    func testSection34_simpleFourSymbolsTreeSelect1() throws {
        var bits: [Bool] = []
        func append(_ n: Int, _ count: Int) {
            for i in 0 ..< count {
                bits.append((n >> i) & 1 == 1)
            }
        }
        append(1, 2)  // indicator: 1 = simple
        append(3, 2)  // NSYM - 1 = 3
        append(1, 8); append(2, 8); append(3, 8); append(4, 8)
        append(1, 1)  // tree-select = 1
        let bytes = packBits(bits)
        var br = BitReader(bytes)
        _ = try br.readBits(2)  // indicator
        let code = try SimplePrefixCodeDecoder.decode(&br, alphabetSize: 256)
        XCTAssertEqual(code.codeLengths, [1, 2, 3, 3])
    }

    /// A duplicate symbol in a simple prefix code throws with the §3.4 rule.
    func testSection34_duplicateSymbolThrows() {
        var bits: [Bool] = []
        func append(_ n: Int, _ count: Int) {
            for i in 0 ..< count {
                bits.append((n >> i) & 1 == 1)
            }
        }
        append(1, 2)  // indicator: 1 = simple
        append(1, 2)  // NSYM - 1 = 1 (2 symbols)
        append(65, 8); append(65, 8)  // duplicate symbol 65
        let bytes = packBits(bits)
        var br = BitReader(bytes)
        _ = try? br.readBits(2)
        XCTAssertThrowsError(try SimplePrefixCodeDecoder.decode(&br, alphabetSize: 256)) { error in
            guard let e = error as? BrotliError else {
                return XCTFail("expected BrotliError, got \(error)")
            }
            XCTAssertTrue(e.rule.contains("§3.4"), "rule \(e.rule) does not name §3.4")
        }
    }

    /// A symbol outside the alphabet throws with the §3.4 rule. The check
    /// triggers for a non-power-of-2 alphabet: with an alphabet of 100 symbols,
    /// ALPHABET_BITS = Log2Floor(99) = 7, so a 7-bit symbol can be up to 127,
    /// and a symbol >= 100 is outside the alphabet.
    func testSection34_symbolOutsideAlphabetThrows() {
        var bits: [Bool] = []
        func append(_ n: Int, _ count: Int) {
            for i in 0 ..< count {
                bits.append((n >> i) & 1 == 1)
            }
        }
        append(1, 2)  // indicator: 1 = simple
        append(1, 2)  // NSYM - 1 = 1
        append(50, 7); append(120, 7)  // 120 >= 100, outside the alphabet
        let bytes = packBits(bits)
        var br = BitReader(bytes)
        _ = try? br.readBits(2)
        XCTAssertThrowsError(try SimplePrefixCodeDecoder.decode(&br, alphabetSize: 100)) { error in
            guard let e = error as? BrotliError else {
                return XCTFail("expected BrotliError, got \(error)")
            }
            XCTAssertTrue(e.rule.contains("§3.4"), "rule \(e.rule) does not name §3.4")
        }
    }

    /// The canonical prefix code construction (§3.2): the RFC's example,
    /// alphabet ABCDEFGH with bit lengths (3,3,3,3,3,2,4,4).
    func testSection32_canonicalConstruction() throws {
        let codeLengths = [3, 3, 3, 3, 3, 2, 4, 4]
        let table = try ComplexPrefixCodeDecoder.buildHuffmanTable(codeLengths: codeLengths)
        // The RFC's expected codes:
        //   A(0) 3 -> 010, B(1) 3 -> 011, C(2) 3 -> 100, D(3) 3 -> 101,
        //   E(4) 3 -> 110, F(5) 2 -> 00, G(6) 4 -> 1110, H(7) 4 -> 1111.
        XCTAssertEqual(table.symbolToCode[0], 0b010)
        XCTAssertEqual(table.symbolToCode[1], 0b011)
        XCTAssertEqual(table.symbolToCode[2], 0b100)
        XCTAssertEqual(table.symbolToCode[3], 0b101)
        XCTAssertEqual(table.symbolToCode[4], 0b110)
        XCTAssertEqual(table.symbolToCode[5], 0b00)
        XCTAssertEqual(table.symbolToCode[6], 0b1110)
        XCTAssertEqual(table.symbolToCode[7], 0b1111)
        // The bit-length histogram: length 2 -> 1, length 3 -> 5, length 4 -> 2.
        XCTAssertEqual(table.bitLengthCount[2], 1)
        XCTAssertEqual(table.bitLengthCount[3], 5)
        XCTAssertEqual(table.bitLengthCount[4], 2)
    }

    /// The static prefix code over the code-length alphabet (§3.5): each of
    /// the six symbols decodes from its bit pattern. The index is read
    /// least-significant bit first; the first index that gives each symbol is
    /// 0 (symbol 0), 7 (symbol 1), 3 (symbol 2), 2 (symbol 3), 1 (symbol 4),
    /// 15 (symbol 5).
    func testSection35_codeLengthPrefixCode() throws {
        // Symbol 0: index 0 (bits 0,0,0,0). byte 0b00000000.
        var br = BitReader([0b00000000])
        var (len, val) = try readCodeLengthPrefix(&br)
        XCTAssertEqual(len, 2); XCTAssertEqual(val, 0)
        XCTAssertEqual(br.remainingBits, 6)  // consumed 2 of 8 bits
        // Symbol 3: index 2 (bit0=0, bit1=1). byte 0b00000010.
        var br2 = BitReader([0b00000010])
        var (len2, val2) = try readCodeLengthPrefix(&br2)
        XCTAssertEqual(len2, 2); XCTAssertEqual(val2, 3)
        // Symbol 4: index 1 (bit0=1, bit1=0). byte 0b00000001.
        var br3 = BitReader([0b00000001])
        var (len3, val3) = try readCodeLengthPrefix(&br3)
        XCTAssertEqual(len3, 2); XCTAssertEqual(val3, 4)
        // Symbol 2: index 3 (bit0=1, bit1=1). byte 0b00000011.
        var br4 = BitReader([0b00000011])
        var (len4, val4) = try readCodeLengthPrefix(&br4)
        XCTAssertEqual(len4, 3); XCTAssertEqual(val4, 2)
        // Symbol 1: index 7 (bit0=1,bit1=1,bit2=1,bit3=0). byte 0b00000111.
        var br5 = BitReader([0b00000111])
        var (len5, val5) = try readCodeLengthPrefix(&br5)
        XCTAssertEqual(len5, 4); XCTAssertEqual(val5, 1)
        // Symbol 5: index 15 (bit0=1,bit1=1,bit2=1,bit3=1). byte 0b00001111.
        var br6 = BitReader([0b00001111])
        var (len6, val6) = try readCodeLengthPrefix(&br6)
        XCTAssertEqual(len6, 4); XCTAssertEqual(val6, 5)
    }

    /// A truncated stream throws with an offset.
    func testSection3_truncatedThrows() {
        var br = BitReader([])
        XCTAssertThrowsError(try readCodeLengthPrefix(&br)) { error in
            guard let e = error as? BrotliError else {
                return XCTFail("expected BrotliError, got \(error)")
            }
            XCTAssertTrue(e.rule.contains("RFC 7932"), "rule \(e.rule) does not name RFC 7932")
        }
    }

    private func packBits(_ bits: [Bool]) -> [UInt8] {
        var bytes = [UInt8]()
        var i = 0
        while i < bits.count {
            var byte: UInt8 = 0
            for j in 0 ..< 8 {
                if i + j < bits.count && bits[i + j] {
                    byte |= UInt8(1) << UInt8(j)
                }
            }
            bytes.append(byte)
            i += 8
        }
        return bytes
    }
}