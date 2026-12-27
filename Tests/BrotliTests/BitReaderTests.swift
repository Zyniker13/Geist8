import XCTest

@testable import Brotli

/// M1 §1.5.1: the bit reader. Bits are packed into bytes least-significant bit
/// first within each byte; the reader reads them back in that order.
final class BitReaderTests: XCTestCase {
    /// Read bits least-significant bit first within each byte (§1.5.1).
    func testSection151_readBitsLSBFirst() throws {
        // Byte 0b10110001 = 0xB1. Bits LSB first: 1,0,0,0,1,1,0,1.
        var br = BitReader([0xB1])
        XCTAssertEqual(try br.readBits(1), 1)
        XCTAssertEqual(try br.readBits(1), 0)
        XCTAssertEqual(try br.readBits(1), 0)
        XCTAssertEqual(try br.readBits(1), 0)
        XCTAssertEqual(try br.readBits(1), 1)
        XCTAssertEqual(try br.readBits(1), 1)
        XCTAssertEqual(try br.readBits(1), 0)
        XCTAssertEqual(try br.readBits(1), 1)
        XCTAssertTrue(br.isAtEnd)
    }

    /// A multi-byte read spans bytes, least-significant bit first per byte.
    func testReadBitsSpansBytes() throws {
        // Bytes 0x34 0x12. The accumulator pulls byte 0 (0x34) into the low 8
        // bits and byte 1 (0x12) into the next 8, so the low 12 bits LSB-first
        // are 0x34 | (low 4 bits of 0x12 << 8) = 0x34 | (0x2 << 8) = 0x234.
        var br = BitReader([0x34, 0x12])
        XCTAssertEqual(try br.readBits(12), 0x234)
        XCTAssertEqual(br.remainingBits, 4)
    }

    /// Reading more bits than remain throws a truncated error with an offset.
    func testReadBitsTruncatedThrows() {
        var br = BitReader([0xFF])  // 8 bits.
        _ = try? br.readBits(8)
        XCTAssertThrowsError(try br.readBits(1)) { error in
            guard let e = error as? BrotliError else {
                return XCTFail("expected BrotliError, got \(error)")
            }
            XCTAssertTrue(e.rule.contains("RFC 7932"), "rule \(e.rule) does not name RFC 7932")
            XCTAssertNotNil(e.offset, "error has no offset")
        }
    }

    /// peekBits does not consume.
    func testPeekBitsDoesNotConsume() throws {
        var br = BitReader([0xB1, 0x00])
        XCTAssertEqual(try br.peekBits(8), 0xB1)
        XCTAssertEqual(try br.peekBits(8), 0xB1)
        XCTAssertEqual(try br.readBits(8), 0xB1)
        XCTAssertEqual(try br.readBits(8), 0x00)
    }

    /// skipBits advances without returning.
    func testSkipBits() throws {
        var br = BitReader([0xB1, 0x23])
        try br.skipBits(4)
        XCTAssertEqual(try br.readBits(4), 0xB)  // high nibble of 0xB1.
        XCTAssertEqual(try br.readBits(8), 0x23)
    }

    /// alignToByteBoundary skips to the next byte and requires zero padding.
    func testAlignToByteBoundary() throws {
        // 0xB1 = bits 1,0,0,0,1,1,0,1 (LSB first). After 3 bits, 5 remain in
        // the byte; aligning skips 5 bits. The padding bits are bits 3..7 of
        // 0xB1 = 0,1,1,0,1, which are not all zero, so alignment must throw.
        var br = BitReader([0xB1])
        _ = try br.readBits(3)
        XCTAssertThrowsError(try br.alignToByteBoundary()) { error in
            guard let e = error as? BrotliError else {
                return XCTFail("expected BrotliError, got \(error)")
            }
            XCTAssertTrue(e.rule.contains("§9.2"), "rule \(e.rule) does not name §9.2")
        }
        // With zero padding, alignment succeeds. 0b00000001 = bit 0 is 1,
        // bits 1..7 are 0. After 1 bit, 7 zero padding bits remain.
        var br2 = BitReader([0b00000001])
        _ = try br2.readBits(1)
        XCTAssertEqual(try br2.alignToByteBoundary(), 7)
    }

    /// readBytes reads whole bytes in order.
    func testReadBytes() throws {
        var br = BitReader([0xDE, 0xAD, 0xBE, 0xEF])
        let bytes = try br.readBytes(4)
        XCTAssertEqual(bytes, [0xDE, 0xAD, 0xBE, 0xEF])
        XCTAssertTrue(br.isAtEnd)
    }

    /// remainingBits counts down. `remainingBits` is the unread input bits:
    /// `bytes.count * 8 - readPosition`, where `readPosition` is the number of
    /// bits consumed. After reading 5 bits from a 2-byte buffer, 5 bits are
    /// consumed and 11 remain.
    func testRemainingBits() throws {
        var br = BitReader([0x00, 0x00])
        XCTAssertEqual(br.remainingBits, 16)
        _ = try br.readBits(5)
        XCTAssertEqual(br.remainingBits, 11)
        try br.skipBits(11)
        XCTAssertEqual(br.remainingBits, 0)
        XCTAssertTrue(br.isAtEnd)
    }

    /// A 32-bit read works (the accumulator is 64 bits).
    func testReadBits32() throws {
        var br = BitReader([0x78, 0x56, 0x34, 0x12])
        XCTAssertEqual(try br.readBits(32), 0x12345678)
        XCTAssertTrue(br.isAtEnd)
    }
}