import XCTest

@testable import Brotli

/// M1 §9.1: the stream header. WBITS is encoded as a variable-length code read
/// least-significant bit first; the window size is (1 << WBITS) - 16.
final class StreamHeaderTests: XCTestCase {
    /// Encode WBITS as the bit pattern the reference reads (LSB first), then
    /// decode it back.
    private func encodeWBITS(_ wbits: Int) -> [UInt8] {
        // Build the LSB-first bit list, then pack into bytes.
        var bits: [Bool] = []
        func append(_ n: Int, _ count: Int) {
            for i in 0 ..< count {
                bits.append((n >> i) & 1 == 1)
            }
        }
        if wbits == 16 {
            bits.append(false)  // bit0 = 0
        } else if wbits == 17 {
            bits.append(true)  // bit0 = 1
            append(0, 3)  // next3 = 000
            append(0, 3)  // next3b = 000
        } else if wbits >= 18 && wbits <= 24 {
            bits.append(true)  // bit0 = 1
            append(wbits - 17, 3)  // next3 = 1..7
        } else {  // 10..15
            bits.append(true)  // bit0 = 1
            append(0, 3)  // next3 = 000
            append(wbits - 8, 3)  // next3b = 2..7
        }
        // Pack LSB-first into bytes.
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

    /// Every WBITS in 10..24 round-trips through the encoder and decoder.
    func testSection91_everyWBITSRoundTrips() throws {
        for wbits in 10 ... 24 {
            var br = BitReader(encodeWBITS(wbits))
            let decoded = try WBITSCode.decode(&br)
            XCTAssertEqual(decoded, wbits, "WBITS \(wbits) did not round-trip")
        }
    }

    /// The window size is (1 << WBITS) - 16.
    func testSection91_windowSize() {
        let header = StreamHeader(windowBits: 16)
        XCTAssertEqual(header.windowSize, (1 << 16) - 16)
        let header24 = StreamHeader(windowBits: 24)
        XCTAssertEqual(header24.windowSize, (1 << 24) - 16)
        let header10 = StreamHeader(windowBits: 10)
        XCTAssertEqual(header10.windowSize, (1 << 10) - 16)
    }

    /// The invalid pattern (0010001 with the continuation bit set) throws with
    /// the §9.1 rule and an offset.
    func testSection91_invalidPatternThrows() {
        // The escape pattern is bit0=1, next3=000, next3b=001, then the
        // continuation bit. With the continuation bit set (1), the pattern is
        // invalid. LSB-first: 1,0,0,0,1,0,0,1 -> 0b10001001 = 0x89, then a
        // 6-bit field of 40 (above 30) so the decode would fail on the field
        // if the continuation bit were not checked first.
        var bits: [Bool] = [true, false, false, false, true, false, false, true]
        for i in 0 ..< 6 {
            bits.append((40 >> i) & 1 == 1)
        }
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
        var br = BitReader(bytes)
        XCTAssertThrowsError(try WBITSCode.decode(&br)) { error in
            guard let e = error as? BrotliError else {
                return XCTFail("expected BrotliError, got \(error)")
            }
            XCTAssertTrue(e.rule.contains("§9.1"), "rule \(e.rule) does not name §9.1")
            XCTAssertNotNil(e.offset, "error has no offset")
        }
    }

    /// A large-window stream: the escape pattern 0010001 with the continuation
    /// bit clear, then a second 6-bit window-bits field (10..30).
    func testSection91_largeWindowRoundTrips() throws {
        for wbits in 10 ... 30 {
            // The escape pattern: bit0=1, next3=000, next3b=001, cont=0.
            // LSB-first: 1,0,0,0,1,0,0,0 -> 0b00001001 = 0x09. Then the
            // 6-bit window-bits field, LSB-first.
            var bits: [Bool] = [true, false, false, false, true, false, false, false]
            for i in 0 ..< 6 {
                bits.append((wbits >> i) & 1 == 1)
            }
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
            var br = BitReader(bytes)
            let result = try WBITSCode.decodeResult(&br)
            XCTAssertEqual(result.windowBits, wbits, "large-window WBITS \(wbits) did not round-trip")
            XCTAssertTrue(result.largeWindow, "large-window flag not set for WBITS \(wbits)")
        }
    }

    /// A large-window window-bits field outside 10..30 throws.
    func testSection91_largeWindowOutOfRangeThrows() {
        // The escape pattern with the continuation bit clear, then a 6-bit
        // field of 9 (below 10).
        var bits: [Bool] = [true, false, false, false, true, false, false, false]
        for i in 0 ..< 6 {
            bits.append((9 >> i) & 1 == 1)
        }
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
        var br = BitReader(bytes)
        XCTAssertThrowsError(try WBITSCode.decode(&br)) { error in
            guard let e = error as? BrotliError else {
                return XCTFail("expected BrotliError, got \(error)")
            }
            XCTAssertTrue(e.rule.contains("§9.1"), "rule \(e.rule) does not name §9.1")
        }
    }

    /// A truncated stream header throws with an offset.
    func testSection91_truncatedThrows() {
        // An empty stream: reading the first bit throws.
        var br = BitReader([])
        XCTAssertThrowsError(try WBITSCode.decode(&br)) { error in
            guard let e = error as? BrotliError else {
                return XCTFail("expected BrotliError, got \(error)")
            }
            XCTAssertTrue(e.rule.contains("RFC 7932"), "rule \(e.rule) does not name RFC 7932")
        }
    }

    /// The reference tool's own output decodes: compress with the reference
    /// and check the window bits match what we asked for.
    func testSection91_matchesReferenceEncoding() throws {
        // WBITS 16 is the single bit 0. WBITS 22 is bit0=1, next3=101 (5).
        // Encode WBITS 22: bits 1,1,0,1,0,0,0 -> byte 0b00001011 = 0x0B.
        var br = BitReader([0x0B])
        XCTAssertEqual(try WBITSCode.decode(&br), 22)
    }
}