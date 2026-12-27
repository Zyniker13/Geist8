import XCTest

@testable import Brotli

/// M1 §9.2: the meta-block header. ISLAST, ISLASTEMPTY, MNIBBLES, MLEN,
/// ISUNCOMPRESSED, and the metadata fields.
final class MetaBlockHeaderTests: XCTestCase {
    /// Encode a meta-block header's leading bits (ISLAST, ISLASTEMPTY,
    /// MNIBBLES, MLEN nibbles, ISUNCOMPRESSED) LSB-first into bytes.
    private func encodeHeader(isLast: Bool, isLastEmpty: Bool = false,
                              nibbles: Int, mlenMinus1: [Int],
                              isUncompressed: Bool = false) -> [UInt8] {
        var bits: [Bool] = []
        func append(_ n: Int, _ count: Int) {
            for i in 0 ..< count {
                bits.append((n >> i) & 1 == 1)
            }
        }
        bits.append(isLast)
        if isLast {
            bits.append(isLastEmpty)
            if isLastEmpty {
                return packBits(bits)  // stream ends here
            }
        }
        // MNIBBLES: 0b00 -> 4, 0b01 -> 5, 0b10 -> 6, 0b11 -> metadata.
        switch nibbles {
        case 4: append(0, 2)
        case 5: append(1, 2)
        case 6: append(2, 2)
        default: append(3, 2)  // metadata
        }
        if nibbles != 3 {
            // MLEN - 1 in nibbles (LSB first).
            for nibble in mlenMinus1 {
                append(nibble, 4)
            }
            if !isLast {
                bits.append(isUncompressed)
            }
        }
        return packBits(bits)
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

    /// A 4-nibble compressed meta-block, not last, MLEN = 0x1234 + 1.
    func testSection92_fourNibbleCompressed() throws {
        // MLEN - 1 = 0x1234, nibbles LSB first: 4, 3, 2, 1.
        let bytes = encodeHeader(isLast: false, nibbles: 4, mlenMinus1: [4, 3, 2, 1])
        var br = BitReader(bytes)
        let header = try MetaBlockHeaderDecoder.decode(&br)
        XCTAssertFalse(header.isLast)
        XCTAssertEqual(header.uncompressedLength, 0x1234 + 1)
        XCTAssertEqual(header.kind, .compressed)
    }

    /// A 6-nibble meta-block, MLEN = 0x123456 + 1.
    func testSection92_sixNibble() throws {
        let bytes = encodeHeader(isLast: false, nibbles: 6, mlenMinus1: [6, 5, 4, 3, 2, 1])
        var br = BitReader(bytes)
        let header = try MetaBlockHeaderDecoder.decode(&br)
        XCTAssertEqual(header.uncompressedLength, 0x123456 + 1)
    }

    /// ISLAST + ISLASTEMPTY: the stream ends, kind is empty.
    func testSection92_isLastEmpty() throws {
        // ISLAST=1, ISLASTEMPTY=1.
        let bytes = packBits([true, true])
        var br = BitReader(bytes)
        let header = try MetaBlockHeaderDecoder.decode(&br)
        XCTAssertTrue(header.isLast)
        XCTAssertEqual(header.kind, .empty)
        XCTAssertEqual(header.uncompressedLength, 0)
    }

    /// ISLAST without ISLASTEMPTY, then a 4-nibble length.
    func testSection92_isLastWithLength() throws {
        let bytes = encodeHeader(isLast: true, nibbles: 4, mlenMinus1: [1, 0, 0, 0])
        var br = BitReader(bytes)
        let header = try MetaBlockHeaderDecoder.decode(&br)
        XCTAssertTrue(header.isLast)
        XCTAssertEqual(header.uncompressedLength, 1 + 1)  // MLEN - 1 = 1
        XCTAssertEqual(header.kind, .compressed)
    }

    /// ISUNCOMPRESSED set on a non-last meta-block.
    func testSection92_isUncompressed() throws {
        let bytes = encodeHeader(isLast: false, nibbles: 4, mlenMinus1: [2, 0, 0, 0],
                                 isUncompressed: true)
        var br = BitReader(bytes)
        let header = try MetaBlockHeaderDecoder.decode(&br)
        XCTAssertFalse(header.isLast)
        XCTAssertEqual(header.kind, .uncompressed)
        XCTAssertEqual(header.uncompressedLength, 2 + 1)
    }

    /// A metadata meta-block (MNIBBLES = 0b11) with MSKIPBYTES = 1.
    func testSection92_metadata() throws {
        var bits: [Bool] = []
        func append(_ n: Int, _ count: Int) {
            for i in 0 ..< count {
                bits.append((n >> i) & 1 == 1)
            }
        }
        bits.append(false)  // ISLAST = 0
        append(3, 2)  // MNIBBLES = 0b11 (metadata)
        bits.append(false)  // reserved = 0
        append(1, 2)  // MSKIPBYTES = 1
        append(0x05, 8)  // MSKIPLEN - 1 = 5, so MSKIPLEN = 6
        let bytes = packBits(bits)
        var br = BitReader(bytes)
        let header = try MetaBlockHeaderDecoder.decode(&br)
        XCTAssertEqual(header.kind, .metadata)
        XCTAssertEqual(header.metadataLength, 6)
    }

    /// A metadata meta-block with MSKIPBYTES = 0: an empty meta-block.
    func testSection92_metadataEmpty() throws {
        var bits: [Bool] = []
        func append(_ n: Int, _ count: Int) {
            for i in 0 ..< count {
                bits.append((n >> i) & 1 == 1)
            }
        }
        bits.append(false)  // ISLAST = 0
        append(3, 2)  // MNIBBLES = 0b11 (metadata)
        bits.append(false)  // reserved = 0
        append(0, 2)  // MSKIPBYTES = 0
        let bytes = packBits(bits)
        var br = BitReader(bytes)
        let header = try MetaBlockHeaderDecoder.decode(&br)
        XCTAssertEqual(header.kind, .empty)
    }

    /// An exuberrant nibble (the last nibble of a >4-nibble length is zero)
    /// throws with the §9.2 rule.
    func testSection92_exuberrantNibbleThrows() {
        // 6 nibbles, last nibble = 0.
        let bytes = encodeHeader(isLast: false, nibbles: 6, mlenMinus1: [1, 0, 0, 0, 0, 0])
        var br = BitReader(bytes)
        XCTAssertThrowsError(try MetaBlockHeaderDecoder.decode(&br)) { error in
            guard let e = error as? BrotliError else {
                return XCTFail("expected BrotliError, got \(error)")
            }
            XCTAssertTrue(e.rule.contains("§9.2"), "rule \(e.rule) does not name §9.2")
        }
    }

    /// A metadata meta-block with a non-zero reserved bit throws.
    func testSection92_metadataReservedBitThrows() {
        var bits: [Bool] = [false]  // ISLAST = 0
        bits.append(true); bits.append(true)  // MNIBBLES = 0b11
        bits.append(true)  // reserved = 1 (must be 0)
        let bytes = packBits(bits)
        var br = BitReader(bytes)
        XCTAssertThrowsError(try MetaBlockHeaderDecoder.decode(&br)) { error in
            guard let e = error as? BrotliError else {
                return XCTFail("expected BrotliError, got \(error)")
            }
            XCTAssertTrue(e.rule.contains("§9.2"), "rule \(e.rule) does not name §9.2")
        }
    }

    /// A truncated meta-block header throws with an offset.
    func testSection92_truncatedThrows() {
        var br = BitReader([])
        XCTAssertThrowsError(try MetaBlockHeaderDecoder.decode(&br)) { error in
            guard let e = error as? BrotliError else {
                return XCTFail("expected BrotliError, got \(error)")
            }
            XCTAssertTrue(e.rule.contains("RFC 7932"), "rule \(e.rule) does not name RFC 7932")
        }
    }

    /// The VarLenUint8 code round-trips for the values it encodes.
    func testSection92_varLenUint8() throws {
        // Value 0: bit 0.
        var br = BitReader([0x00])
        XCTAssertEqual(try VarLenUint8.decode(&br), 0)
        // Value 1: bits 1, 000.
        var br2 = BitReader([0b00000001])  // LSB first: 1,0,0,0,...
        XCTAssertEqual(try VarLenUint8.decode(&br2), 1)
        // Value 2: bits 1, 001 (next3=1, then 1 more bit = 0) -> (1<<1)+0 = 2.
        // LSB first: 1, then 1,0,0 (next3=1), then 0 (1 extra bit).
        // bits: 1,1,0,0,0 -> byte 0b00000011 = 0x03.
        var br3 = BitReader([0x03])
        XCTAssertEqual(try VarLenUint8.decode(&br3), 2)
    }
}